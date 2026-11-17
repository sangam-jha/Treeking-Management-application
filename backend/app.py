import os
import uuid
from flask import Flask, request, jsonify
from flask_restful import Api
from flask_cors import CORS
from flask_security import Security, hash_password
from config import Config
from database import db
from user_datastore import user_datastore

# Store reference to app for background tasks
_app_ref = None

def create_app():
    global _app_ref
    app = Flask(__name__)
    app.config.from_object(Config)

    # Initialize CORS for REST endpoints
    CORS(app, resources={r"/api/*": {"origins": "*"}})

    # Initialize DB
    db.init_app(app)

    # Initialize Flask-Security (token based authentication)
    security = Security(app, user_datastore)

    # API-only behaviour: never redirect unauthenticated/unauthorized API
    # requests to an HTML login page - always answer with clean JSON
    # (401/403) so the Vue/Axios client can handle them properly.
    # NOTE: must return a bare Response object (not a (body, code) tuple),
    # otherwise Flask-RESTful tries to JSON-serialize the Response itself.
    def api_unauthn_handler(mechanisms=None, headers=None):
        resp = jsonify({'message': 'Authentication required. Please log in.'})
        resp.status_code = 401
        return resp

    def api_unauthz_handler(func_name=None, params=None):
        resp = jsonify({'message': 'You do not have permission to perform this action.'})
        resp.status_code = 403
        return resp

    security.unauthn_handler(api_unauthn_handler)
    security.unauthz_handler(api_unauthz_handler)

    # Register Flask-RESTful APIs
    api = Api(app, prefix='/api/v1')

    # Authentication endpoints
    from controllers.auth_apis import LoginResource, RegisterResource, LogoutResource
    api.add_resource(LoginResource, '/auth/login')
    api.add_resource(RegisterResource, '/auth/register')
    api.add_resource(LogoutResource, '/auth/logout')

    # Admin endpoints
    from controllers.admin_apis import (
        AdminStatsResource, AdminTreksResource, AdminTrekResource,
        AdminAssignStaffResource, AdminStaffResource, AdminStaffActionResource,
        AdminUsersResource, AdminUserActionResource, AdminBookingsResource,
        AdminTriggerDailyRemindersResource, AdminTriggerMonthlyReportResource
    )
    api.add_resource(AdminStatsResource, '/admin/stats')
    api.add_resource(AdminTreksResource, '/admin/treks')
    api.add_resource(AdminTrekResource, '/admin/treks/<int:trek_id>')
    api.add_resource(AdminAssignStaffResource, '/admin/treks/<int:trek_id>/assign')
    api.add_resource(AdminStaffResource, '/admin/staff')
    api.add_resource(AdminStaffActionResource, '/admin/staff/<int:staff_id>/action')
    api.add_resource(AdminUsersResource, '/admin/users')
    api.add_resource(AdminUserActionResource, '/admin/users/<int:user_id>/action')
    api.add_resource(AdminBookingsResource, '/admin/bookings')
    api.add_resource(AdminTriggerDailyRemindersResource, '/admin/tasks/trigger-daily-reminders')
    api.add_resource(AdminTriggerMonthlyReportResource, '/admin/tasks/trigger-monthly-report')

    # Staff endpoints
    from controllers.staff_apis import StaffDashboardResource, StaffTrekManageResource, StaffParticipantsResource
    api.add_resource(StaffDashboardResource, '/staff/dashboard')
    api.add_resource(StaffTrekManageResource, '/staff/treks/<int:trek_id>')
    api.add_resource(StaffParticipantsResource, '/staff/treks/<int:trek_id>/participants')

    # User (Trekker) endpoints
    from controllers.user_apis import (
        UserProfileResource, UserTreksResource, UserBookingsResource,
        UserBookingCancelResource, UserBookingPayResource, UserExportBookingsResource
    )
    api.add_resource(UserProfileResource, '/user/profile')
    api.add_resource(UserTreksResource, '/user/treks')
    api.add_resource(UserBookingsResource, '/user/bookings')
    api.add_resource(UserBookingCancelResource, '/user/bookings/<int:booking_id>/cancel')
    api.add_resource(UserBookingPayResource, '/user/bookings/<int:booking_id>/pay')
    api.add_resource(UserExportBookingsResource, '/user/bookings/export')

    # Notifications endpoints (all roles)
    from controllers.notification_apis import UserNotificationsResource, UserNotificationReadResource
    api.add_resource(UserNotificationsResource, '/notifications')
    api.add_resource(UserNotificationReadResource, '/notifications/<int:notification_id>/read')

    # Initialize Database tables & default admin (created programmatically)
    with app.app_context():
        db.create_all()
        create_default_roles_and_admin()

    # Note: Celery is configured independently in celery_app.py (reads Config
    # directly, no app instance needed), so no init step is required here.

    _app_ref = app
    return app

def create_default_roles_and_admin():
    """
    Creates the three roles (admin, staff, user) and pre-creates the single
    Admin superuser account programmatically. No admin registration exists.
    """
    # Create roles
    admin_role = user_datastore.find_or_create_role(name='admin', description='Administrator')
    user_datastore.find_or_create_role(name='staff', description='Trek Staff')
    user_datastore.find_or_create_role(name='user', description='Trekker (User)')
    db.session.commit()

    # Create the single admin superuser if it does not exist
    admin_email = 'admin@trekapp.com'
    if not user_datastore.find_user(email=admin_email):
        user_datastore.create_user(
            email=admin_email,
            password=hash_password('admin123'),
            name='Administrator',
            active=True,
            fs_uniquifier=str(uuid.uuid4()),
            roles=[admin_role]
        )
        db.session.commit()
        print(f"[*] Pre-existing superuser created: {admin_email} / admin123")

def current_app_context():
    return _app_ref

# Expose app for runners/WSGI/Celery
app = create_app()

if __name__ == '__main__':
    # threaded=True so one slow request never blocks every other request
    app.run(host='0.0.0.0', port=5000, debug=True, threaded=True)
