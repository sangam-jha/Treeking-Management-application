from flask import request
from flask_restful import Resource
from flask_security import auth_required, roles_required
from database import db
from models import User, Role, StaffProfile, Trek, Booking
from user_datastore import user_datastore
from flask_security.utils import hash_password
from celery_app import daily_reminders_task, monthly_report_task, run_async_task
from datetime import date
import uuid


def trek_to_dict(trek):
    """Serialize a Trek with its staff name and booking count."""
    return {
        'id': trek.id,
        'name': trek.name,
        'location': trek.location,
        'description': trek.description,
        'difficulty': trek.difficulty,
        'duration_days': trek.duration_days,
        'available_slots': trek.available_slots,
        'assigned_staff_id': trek.assigned_staff_id,
        'assigned_staff_name': trek.assigned_staff.user.name if trek.assigned_staff else None,
        'status': trek.status,
        'start_date': trek.start_date.strftime('%Y-%m-%d'),
        'end_date': trek.end_date.strftime('%Y-%m-%d'),
        'booked_count': Booking.query.filter_by(trek_id=trek.id, status='Booked').count()
    }


# ----------------- STATS -----------------

class AdminStatsResource(Resource):
    """Admin dashboard: totals + simple trekking statistics (popular treks)."""

    @auth_required('token')
    @roles_required('admin')
    def get(self):
        total_treks = Trek.query.count()
        total_users = User.query.join(User.roles).filter(Role.name == 'user').count()
        total_staff = StaffProfile.query.count()
        total_bookings = Booking.query.count()
        total_booked = Booking.query.filter_by(status='Booked').count()
        total_completed = Booking.query.filter_by(status='Completed').count()
        total_cancelled = Booking.query.filter_by(status='Cancelled').count()

        # Popular treks: top 5 by number of active bookings
        popular = []
        treks = Trek.query.all()
        for trek in treks:
            count = Booking.query.filter(Booking.trek_id == trek.id, Booking.status != 'Cancelled').count()
            if count > 0:
                popular.append({'name': trek.name, 'location': trek.location, 'bookings': count})
        popular = sorted(popular, key=lambda t: t['bookings'], reverse=True)[:5]

        return {
            'total_treks': total_treks,
            'total_users': total_users,
            'total_staff': total_staff,
            'total_bookings': total_bookings,
            'bookings_booked': total_booked,
            'bookings_completed': total_completed,
            'bookings_cancelled': total_cancelled,
            'popular_treks': popular
        }, 200


# ----------------- TREK ROUTES -----------------

class AdminTreksResource(Resource):
    """List (with search) and create treks."""

    @auth_required('token')
    @roles_required('admin')
    def get(self):
        search = request.args.get('q', '').strip()
        query = Trek.query
        if search:
            query = query.filter(
                (Trek.name.ilike(f"%{search}%")) | (Trek.location.ilike(f"%{search}%"))
            )
        treks = query.order_by(Trek.start_date.desc()).all()
        return [trek_to_dict(t) for t in treks], 200

    @auth_required('token')
    @roles_required('admin')
    def post(self):
        data = request.get_json() or {}
        name = (data.get('name') or '').strip()
        location = (data.get('location') or '').strip()
        description = (data.get('description') or '').strip()
        difficulty = data.get('difficulty')
        duration_days = data.get('duration_days')
        available_slots = data.get('available_slots')
        start_date = data.get('start_date')
        end_date = data.get('end_date')

        # Backend validation
        if not all([name, location, difficulty, duration_days, available_slots, start_date, end_date]):
            return {'message': 'All fields except description are required'}, 400
        if difficulty not in ['Easy', 'Moderate', 'Hard']:
            return {'message': 'Difficulty must be Easy, Moderate or Hard'}, 400
        try:
            duration_days = int(duration_days)
            available_slots = int(available_slots)
            start = date.fromisoformat(start_date)
            end = date.fromisoformat(end_date)
        except (ValueError, TypeError):
            return {'message': 'Invalid numbers or dates (use YYYY-MM-DD)'}, 400
        if duration_days < 1 or available_slots < 1:
            return {'message': 'Duration and slots must be at least 1'}, 400
        if start <= date.today():
            return {'message': 'Trek start date must be in the future'}, 400
        if end < start:
            return {'message': 'End date cannot be before start date'}, 400

        trek = Trek(
            name=name,
            location=location,
            description=description,
            difficulty=difficulty,
            duration_days=duration_days,
            available_slots=available_slots,
            status='Pending',  # Admin approves it afterwards
            start_date=start,
            end_date=end
        )
        db.session.add(trek)
        db.session.commit()
        return {'message': 'Trek created successfully', 'id': trek.id}, 201


class AdminTrekResource(Resource):
    """Update or remove a single trek."""

    @auth_required('token')
    @roles_required('admin')
    def put(self, trek_id):
        trek = Trek.query.get(trek_id)
        if not trek:
            return {'message': 'Trek not found'}, 404

        data = request.get_json() or {}

        if 'name' in data:
            trek.name = (data['name'] or '').strip() or trek.name
        if 'location' in data:
            trek.location = (data['location'] or '').strip() or trek.location
        if 'description' in data:
            trek.description = data['description']
        if 'difficulty' in data:
            if data['difficulty'] not in ['Easy', 'Moderate', 'Hard']:
                return {'message': 'Difficulty must be Easy, Moderate or Hard'}, 400
            trek.difficulty = data['difficulty']
        if 'duration_days' in data:
            try:
                trek.duration_days = int(data['duration_days'])
            except (ValueError, TypeError):
                return {'message': 'Invalid duration'}, 400
        if 'available_slots' in data:
            try:
                slots = int(data['available_slots'])
            except (ValueError, TypeError):
                return {'message': 'Invalid slots'}, 400
            booked = Booking.query.filter_by(trek_id=trek.id, status='Booked').count()
            if slots < booked:
                return {'message': f'Cannot set slots below current bookings ({booked})'}, 400
            trek.available_slots = slots
        if 'start_date' in data:
            try:
                trek.start_date = date.fromisoformat(data['start_date'])
            except ValueError:
                return {'message': 'Invalid start date (use YYYY-MM-DD)'}, 400
        if 'end_date' in data:
            try:
                trek.end_date = date.fromisoformat(data['end_date'])
            except ValueError:
                return {'message': 'Invalid end date (use YYYY-MM-DD)'}, 400
        if 'status' in data:
            # Admin controls Pending <-> Approved; Open/Closed/Completed belong to staff
            if data['status'] not in ['Pending', 'Approved']:
                return {'message': 'Admin can only set status to Pending or Approved'}, 400
            trek.status = data['status']

        if trek.end_date < trek.start_date:
            return {'message': 'End date cannot be before start date'}, 400

        db.session.commit()
        return {'message': 'Trek updated successfully'}, 200

    @auth_required('token')
    @roles_required('admin')
    def delete(self, trek_id):
        trek = Trek.query.get(trek_id)
        if not trek:
            return {'message': 'Trek not found'}, 404

        # Protect user trekking history: block removal while active bookings exist
        active_bookings = Booking.query.filter_by(trek_id=trek.id, status='Booked').count()
        if active_bookings > 0:
            return {'message': f'Cannot remove: {active_bookings} active booking(s) exist for this trek'}, 400

        db.session.delete(trek)
        db.session.commit()
        return {'message': 'Trek removed successfully'}, 200


class AdminAssignStaffResource(Resource):
    """Assign (or unassign with staff_id = null) a staff member to a trek."""

    @auth_required('token')
    @roles_required('admin')
    def put(self, trek_id):
        trek = Trek.query.get(trek_id)
        if not trek:
            return {'message': 'Trek not found'}, 404

        data = request.get_json() or {}
        staff_id = data.get('staff_id')

        if staff_id in (None, '', 'null'):
            trek.assigned_staff_id = None
            db.session.commit()
            return {'message': 'Staff unassigned from trek'}, 200

        staff = StaffProfile.query.get(staff_id)
        if not staff:
            return {'message': 'Staff member not found'}, 404
        if staff.user.is_blacklisted or not staff.user.active:
            return {'message': 'Cannot assign a deactivated/blacklisted staff member'}, 400

        trek.assigned_staff_id = staff.id
        db.session.commit()
        return {'message': f"Staff '{staff.user.name}' assigned to trek '{trek.name}'"}, 200


# ----------------- STAFF MANAGEMENT -----------------

def staff_to_dict(staff):
    user = staff.user
    status = 'Blacklisted' if user.is_blacklisted else ('Active' if user.active else staff.status)
    assigned = [{'id': t.id, 'name': t.name, 'status': t.status} for t in staff.assigned_treks]
    return {
        'id': staff.id,
        'user_id': user.id,
        'name': user.name,
        'email': user.email,
        'contact': staff.contact,
        'status': status,
        'assigned_treks': assigned,
        'assigned_count': len(assigned)
    }


class AdminStaffResource(Resource):
    """List (with search) and add trek staff."""

    @auth_required('token')
    @roles_required('admin')
    def get(self):
        search = request.args.get('q', '').strip()
        query = StaffProfile.query.join(User)
        if search:
            query = query.filter(
                (User.name.ilike(f"%{search}%")) |
                (User.email.ilike(f"%{search}%")) |
                (StaffProfile.contact.ilike(f"%{search}%"))
            )
        return [staff_to_dict(s) for s in query.all()], 200

    @auth_required('token')
    @roles_required('admin')
    def post(self):
        data = request.get_json() or {}
        name = (data.get('name') or '').strip()
        email = (data.get('email') or '').strip().lower()
        contact = (data.get('contact') or '').strip()
        password = data.get('password')

        if not all([name, email, password]):
            return {'message': 'Name, email and password are required'}, 400
        if len(password) < 6:
            return {'message': 'Password must be at least 6 characters long'}, 400
        if user_datastore.find_user(email=email):
            return {'message': 'User with this email already exists'}, 400

        staff_role = Role.query.filter_by(name='staff').first()
        if not staff_role:
            staff_role = Role(name='staff', description='Trek Staff')
            db.session.add(staff_role)
            db.session.commit()

        # Create staff login account + staff profile (staff cannot self-register)
        new_user = user_datastore.create_user(
            email=email,
            password=hash_password(password),
            name=name,
            phone=contact,
            active=True,
            fs_uniquifier=str(uuid.uuid4()),
            roles=[staff_role]
        )
        db.session.flush()

        staff_profile = StaffProfile(user_id=new_user.id, contact=contact, status='Active')
        db.session.add(staff_profile)
        db.session.commit()

        return {'message': f"Staff member '{name}' created successfully"}, 201


class AdminStaffActionResource(Resource):
    """Deactivate / activate / blacklist / unblacklist a staff member."""

    @auth_required('token')
    @roles_required('admin')
    def put(self, staff_id):
        staff = StaffProfile.query.get(staff_id)
        if not staff:
            return {'message': 'Staff member not found'}, 404

        action = (request.get_json() or {}).get('action')
        if action == 'deactivate':
            staff.user.active = False
            staff.status = 'Inactive'
        elif action == 'activate':
            staff.user.active = True
            staff.status = 'Active'
        elif action == 'blacklist':
            staff.user.is_blacklisted = True
            staff.user.active = False
            staff.status = 'Blacklisted'
        elif action == 'unblacklist':
            staff.user.is_blacklisted = False
            staff.user.active = True
            staff.status = 'Active'
        else:
            return {'message': 'Invalid action'}, 400

        db.session.commit()
        return {'message': f"Staff member has been {action}d successfully"}, 200


# ----------------- USER (TREKKER) MANAGEMENT -----------------

class AdminUsersResource(Resource):
    """View and search all registered trekkers."""

    @auth_required('token')
    @roles_required('admin')
    def get(self):
        search = request.args.get('q', '').strip()
        query = User.query.join(User.roles).filter(Role.name == 'user')
        if search:
            query = query.filter(
                (User.name.ilike(f"%{search}%")) | (User.email.ilike(f"%{search}%"))
            )
        result = []
        for user in query.all():
            active_bookings = Booking.query.filter_by(user_id=user.id, status='Booked').count()
            result.append({
                'id': user.id,
                'name': user.name,
                'email': user.email,
                'phone': user.phone,
                'status': 'Blacklisted' if user.is_blacklisted else ('Active' if user.active else 'Deactivated'),
                'total_bookings': Booking.query.filter_by(user_id=user.id).count(),
                'active_bookings': active_bookings
            })
        return result, 200


class AdminUserActionResource(Resource):
    """Deactivate / activate / blacklist / unblacklist a trekker."""

    @auth_required('token')
    @roles_required('admin')
    def put(self, user_id):
        user = User.query.get(user_id)
        if not user or user.role_name() != 'user':
            return {'message': 'Trekker not found'}, 404

        action = (request.get_json() or {}).get('action')
        if action == 'deactivate':
            user.active = False
        elif action == 'activate':
            user.active = True
        elif action == 'blacklist':
            user.is_blacklisted = True
            user.active = False
        elif action == 'unblacklist':
            user.is_blacklisted = False
            user.active = True
        else:
            return {'message': 'Invalid action'}, 400

        db.session.commit()
        return {'message': f'User has been {action}d successfully'}, 200


# ----------------- ALL BOOKINGS (HISTORY) -----------------

class AdminBookingsResource(Resource):
    """View all historical trekking data (every booking ever made)."""

    @auth_required('token')
    @roles_required('admin')
    def get(self):
        search = request.args.get('q', '').strip()
        query = Booking.query.join(Booking.user).join(Booking.trek)
        if search:
            query = query.filter(
                (User.email.ilike(f"%{search}%")) |
                (User.name.ilike(f"%{search}%")) |
                (Trek.name.ilike(f"%{search}%")) |
                (Booking.status.ilike(f"%{search}%"))
            )
        bookings = query.order_by(Booking.booking_date.desc()).all()
        return [booking_to_dict(b) for b in bookings], 200


def booking_to_dict(b):
    return {
        'id': b.id,
        'user_id': b.user_id,
        'user_name': b.user.name,
        'user_email': b.user.email,
        'trek_id': b.trek_id,
        'trek_name': b.trek.name,
        'location': b.trek.location,
        'booking_date': b.booking_date.strftime('%Y-%m-%d %H:%M:%S'),
        'status': b.status,
        'payment_status': b.payment_status,
        'trek_start_date': b.trek.start_date.strftime('%Y-%m-%d'),
        'trek_end_date': b.trek.end_date.strftime('%Y-%m-%d')
    }


# ----------------- MANUAL TASK TRIGGERS (for demo) -----------------

class AdminTriggerDailyRemindersResource(Resource):
    """Fire the scheduled daily-reminders job on demand (instead of waiting for 9 AM)."""

    @auth_required('token')
    @roles_required('admin')
    def post(self):
        run_async_task(daily_reminders_task)
        return {'message': 'Daily reminders task triggered.'}, 200


class AdminTriggerMonthlyReportResource(Resource):
    """Fire the scheduled monthly-report job on demand (instead of waiting for the 1st)."""

    @auth_required('token')
    @roles_required('admin')
    def post(self):
        run_async_task(monthly_report_task)
        return {'message': 'Monthly report task triggered.'}, 200
