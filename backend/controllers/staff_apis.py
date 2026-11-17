from flask import request
from flask_restful import Resource
from flask_security import auth_required, roles_required, current_user
from database import db
from models import StaffProfile, Trek, Booking
from controllers.user_apis import clear_trek_cache


def get_staff_profile():
    """Return the StaffProfile of the currently logged-in staff user."""
    return StaffProfile.query.filter_by(user_id=current_user.id).first()


class StaffDashboardResource(Resource):
    """Assigned treks + number of registered users per trek."""

    @auth_required('token')
    @roles_required('staff')
    def get(self):
        staff = get_staff_profile()
        if not staff:
            return {'message': 'Staff profile not found'}, 404

        treks = Trek.query.filter_by(assigned_staff_id=staff.id).order_by(Trek.start_date).all()
        result = []
        for trek in treks:
            registered = Booking.query.filter_by(trek_id=trek.id, status='Booked').count()
            result.append({
                'id': trek.id,
                'name': trek.name,
                'location': trek.location,
                'description': trek.description,
                'difficulty': trek.difficulty,
                'duration_days': trek.duration_days,
                'available_slots': trek.available_slots,
                'registered_users': registered,
                'status': trek.status,
                'start_date': trek.start_date.strftime('%Y-%m-%d'),
                'end_date': trek.end_date.strftime('%Y-%m-%d')
            })
        return {'staff_name': current_user.name, 'treks': result}, 200


class StaffTrekManageResource(Resource):
    """
    Update trek slots and status - ONLY the assigned staff can manage a trek.
    Staff can open/close a trek and mark it as started (Open) or completed.
    """

    @auth_required('token')
    @roles_required('staff')
    def put(self, trek_id):
        staff = get_staff_profile()
        if not staff:
            return {'message': 'Staff profile not found'}, 404

        trek = Trek.query.get(trek_id)
        if not trek:
            return {'message': 'Trek not found'}, 404

        # Ensure only the assigned staff can manage this trek
        if trek.assigned_staff_id != staff.id:
            return {'message': 'You are not the assigned staff for this trek'}, 403

        data = request.get_json() or {}

        if 'available_slots' in data:
            try:
                slots = int(data['available_slots'])
            except (ValueError, TypeError):
                return {'message': 'Invalid slots value'}, 400
            booked = Booking.query.filter_by(trek_id=trek.id, status='Booked').count()
            if slots < booked:
                return {'message': f'Cannot set slots below currently booked users ({booked})'}, 400
            trek.available_slots = slots

        if 'status' in data:
            new_status = data['status']
            allowed = ['Open', 'Closed', 'Completed']
            if new_status not in allowed:
                return {'message': f'Staff can only set status to: {", ".join(allowed)}'}, 400
            if new_status == 'Open' and trek.status not in ['Approved', 'Closed']:
                return {'message': 'Only an Approved (or Closed) trek can be opened'}, 400
            if new_status == 'Completed' and trek.status in ['Pending', 'Approved']:
                return {'message': 'A trek must be opened before it can be completed'}, 400
            trek.status = new_status

            # When a trek completes, its active bookings become 'Completed'
            # (complete trekking history per user)
            if new_status == 'Completed':
                Booking.query.filter_by(trek_id=trek.id, status='Booked').update({'status': 'Completed'})

        db.session.commit()
        clear_trek_cache()
        return {'message': 'Trek updated successfully'}, 200


class StaffParticipantsResource(Resource):
    """List of registered users (participants) for one of the staff's treks."""

    @auth_required('token')
    @roles_required('staff')
    def get(self, trek_id):
        staff = get_staff_profile()
        if not staff:
            return {'message': 'Staff profile not found'}, 404

        trek = Trek.query.get(trek_id)
        if not trek:
            return {'message': 'Trek not found'}, 404
        if trek.assigned_staff_id != staff.id:
            return {'message': 'You are not the assigned staff for this trek'}, 403

        # Registered users = users with an active booking on this trek
        bookings = Booking.query.filter_by(trek_id=trek.id, status='Booked').order_by(Booking.booking_date).all()
        participants = []
        for b in bookings:
            participants.append({
                'booking_id': b.id,
                'name': b.user.name,
                'email': b.user.email,
                'phone': b.user.phone,
                'booking_date': b.booking_date.strftime('%Y-%m-%d %H:%M:%S'),
                'status': b.status,
                'payment_status': b.payment_status
            })
        return {
            'trek': {
                'id': trek.id,
                'name': trek.name,
                'status': trek.status,
                'available_slots': trek.available_slots,
                'start_date': trek.start_date.strftime('%Y-%m-%d')
            },
            'participants': participants
        }, 200
