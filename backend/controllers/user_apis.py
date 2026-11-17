from flask import request, current_app
from flask_restful import Resource
from flask_security import auth_required, roles_required, current_user
from database import db
from models import Trek, Booking, Notification
from celery_app import export_bookings_csv_task, run_async_task
import redis
import json

# ---------------------------------------------------------------------------
# Redis caching for frequently accessed treks.
# The treks list is cached with an expiry (TTL) so repeated searches are served
# straight from Redis. The cache is cleared whenever treks or bookings change
# (see clear_trek_cache) so users never see stale slot counts or statuses.
# ---------------------------------------------------------------------------
TREK_CACHE_KEY = 'approved_open_treks'

def get_redis_client():
    # Explicit timeouts so a stalled/unreachable Redis never hangs a request -
    # it raises quickly instead, and callers already catch/log that.
    return redis.from_url(
        current_app.config['REDIS_URL'],
        socket_connect_timeout=3,
        socket_timeout=3,
    )

def clear_trek_cache():
    """Remove the cached treks list (called after any trek/booking change)."""
    try:
        r = get_redis_client()
        r.delete(TREK_CACHE_KEY)
    except Exception as e:
        current_app.logger.warning(f"Redis cache clear failed: {e}")


def cached_treks():
    """Return all Approved/Open treks (from cache when possible)."""
    r = get_redis_client()
    try:
        cached = r.get(TREK_CACHE_KEY)
    except Exception as e:
        current_app.logger.warning(f"Redis get failed: {e}")
        cached = None

    if cached:
        return json.loads(cached)

    treks = Trek.query.filter(Trek.status.in_(['Approved', 'Open'])).all()
    data = []
    for trek in treks:
        data.append({
            'id': trek.id,
            'name': trek.name,
            'location': trek.location,
            'description': trek.description,
            'difficulty': trek.difficulty,
            'duration_days': trek.duration_days,
            'available_slots': trek.available_slots,
            'status': trek.status,
            'start_date': trek.start_date.strftime('%Y-%m-%d'),
            'end_date': trek.end_date.strftime('%Y-%m-%d')
        })

    try:
        r.setex(TREK_CACHE_KEY, current_app.config['CACHE_TTL'], json.dumps(data))
    except Exception as e:
        current_app.logger.warning(f"Redis set failed: {e}")

    return data


class UserProfileResource(Resource):
    """View and update the trekker's own profile."""

    @auth_required('token')
    @roles_required('user')
    def get(self):
        return {
            'id': current_user.id,
            'name': current_user.name,
            'email': current_user.email,
            'phone': current_user.phone
        }, 200

    @auth_required('token')
    @roles_required('user')
    def put(self):
        data = request.get_json() or {}
        name = (data.get('name') or '').strip()
        phone = (data.get('phone') or '').strip()

        if name:
            if len(name) < 2:
                return {'message': 'Name must be at least 2 characters long'}, 400
            current_user.name = name
        current_user.phone = phone

        db.session.commit()
        return {'message': 'Profile updated successfully'}, 200


class UserTreksResource(Resource):
    """
    All Approved/Open treks with search & filter:
      ?difficulty=Easy|Moderate|Hard  &location=<text>  &max_duration=<days>
    Served from Redis cache when available.
    """

    @auth_required('token')
    @roles_required('user')
    def get(self):
        treks = cached_treks()

        # Search & filter (applied on the cached result)
        difficulty = request.args.get('difficulty', '').strip()
        location = request.args.get('location', '').strip().lower()
        max_duration = request.args.get('max_duration', '').strip()

        if difficulty:
            treks = [t for t in treks if t['difficulty'] == difficulty]
        if location:
            treks = [t for t in treks if location in t['location'].lower()]
        if max_duration:
            try:
                max_days = int(max_duration)
                treks = [t for t in treks if t['duration_days'] <= max_days]
            except ValueError:
                pass

        return treks, 200


class UserBookingsResource(Resource):
    """Booking history (GET) and booking a trek (POST)."""

    @auth_required('token')
    @roles_required('user')
    def get(self):
        bookings = Booking.query.filter_by(user_id=current_user.id).order_by(Booking.booking_date.desc()).all()
        result = []
        for b in bookings:
            result.append({
                'id': b.id,
                'trek_id': b.trek_id,
                'trek_name': b.trek.name,
                'location': b.trek.location,
                'difficulty': b.trek.difficulty,
                'booking_date': b.booking_date.strftime('%Y-%m-%d %H:%M:%S'),
                'status': b.status,
                'payment_status': b.payment_status,
                'trek_status': b.trek.status,
                'start_date': b.trek.start_date.strftime('%Y-%m-%d'),
                'end_date': b.trek.end_date.strftime('%Y-%m-%d')
            })
        return result, 200

    @auth_required('token')
    @roles_required('user')
    def post(self):
        if current_user.is_blacklisted:
            return {'message': 'You cannot book treks. Your account is blacklisted.'}, 403

        data = request.get_json() or {}
        trek_id = data.get('trek_id')
        if not trek_id:
            return {'message': 'Trek ID is required'}, 400

        trek = Trek.query.get(trek_id)
        if not trek:
            return {'message': 'Trek not found'}, 404

        # Rule: booking allowed only when trek status is Open
        if trek.status != 'Open':
            return {'message': 'Bookings are allowed only when the trek status is Open'}, 400

        # Rule: prevent duplicate bookings for the same trek
        existing = Booking.query.filter(
            Booking.user_id == current_user.id,
            Booking.trek_id == trek.id,
            Booking.status.in_(['Booked', 'Completed'])
        ).first()
        if existing:
            return {'message': 'You have already booked this trek'}, 400

        # Rule: prevent overbooking beyond available slots
        if trek.available_slots <= 0:
            return {'message': 'No slots available for this trek'}, 400

        # Create booking and reduce available slots
        booking = Booking(user_id=current_user.id, trek_id=trek.id, status='Booked')
        trek.available_slots -= 1
        db.session.add(booking)

        # Booking confirmation notification
        db.session.add(Notification(
            user_id=current_user.id,
            message=f"Booking confirmed: '{trek.name}' ({trek.location}) from {trek.start_date.strftime('%Y-%m-%d')} to {trek.end_date.strftime('%Y-%m-%d')}."
        ))
        db.session.commit()
        clear_trek_cache()

        return {'message': 'Trek booked successfully', 'booking_id': booking.id}, 201


class UserBookingCancelResource(Resource):
    """Cancel an active booking (frees the slot again)."""

    @auth_required('token')
    @roles_required('user')
    def put(self, booking_id):
        booking = Booking.query.filter_by(id=booking_id, user_id=current_user.id).first()
        if not booking:
            return {'message': 'Booking not found'}, 404
        if booking.status != 'Booked':
            return {'message': f"Only active bookings can be cancelled (current: {booking.status})"}, 400

        booking.status = 'Cancelled'
        booking.trek.available_slots += 1  # Free the slot

        db.session.add(Notification(
            user_id=current_user.id,
            message=f"Your booking for '{booking.trek.name}' has been cancelled."
        ))
        db.session.commit()
        clear_trek_cache()
        return {'message': 'Booking cancelled successfully'}, 200


class UserBookingPayResource(Resource):
    """Basic payment simulation - marks a booking as Paid."""

    @auth_required('token')
    @roles_required('user')
    def put(self, booking_id):
        booking = Booking.query.filter_by(id=booking_id, user_id=current_user.id).first()
        if not booking:
            return {'message': 'Booking not found'}, 404
        if booking.status != 'Booked':
            return {'message': 'Payment is only allowed for active bookings'}, 400
        if booking.payment_status == 'Paid':
            return {'message': 'This booking is already paid'}, 400

        booking.payment_status = 'Paid'
        db.session.add(Notification(
            user_id=current_user.id,
            message=f"Payment successful for '{booking.trek.name}'. Happy trekking!"
        ))
        db.session.commit()
        return {'message': 'Payment successful'}, 200


class UserExportBookingsResource(Resource):
    """
    User triggered async job - exports the trekking history (bookings) as CSV.
    Runs through Celery; a notification + email alert is sent when done.
    """

    @auth_required('token')
    @roles_required('user')
    def post(self):
        run_async_task(export_bookings_csv_task, current_user.id)
        return {'message': 'CSV export started. You will get a notification once it is ready.'}, 200
