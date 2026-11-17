from flask import request
from flask_restful import Resource
from flask_security import login_user, logout_user
from flask_security.utils import hash_password, verify_password
from database import db
from models import Role
from user_datastore import user_datastore
import uuid
import re


class LoginResource(Resource):
    """Unified login for Admin, Trek Staff and Users (Trekkers)."""

    def post(self):
        data = request.get_json() or {}
        email = data.get('email')
        password = data.get('password')

        if not email or not password:
            return {'message': 'Email and password are required'}, 400

        user = user_datastore.find_user(email=email)
        if not user:
            return {'message': 'Invalid credentials'}, 401

        if not user.active:
            return {'message': 'Your account has been deactivated by the Admin.'}, 403

        if user.is_blacklisted:
            return {'message': 'Your account has been blacklisted by the Admin.'}, 403

        if not verify_password(password, user.password):
            return {'message': 'Invalid credentials'}, 401

        # Perform login and retrieve the auth token
        login_user(user)
        auth_token = user.get_auth_token()

        response_data = {
            'auth_token': auth_token,
            'user_id': user.id,
            'email': user.email,
            'name': user.name,
            'roles': [role.name for role in user.roles]
        }
        return response_data, 200


class RegisterResource(Resource):
    """Self-registration for Users (Trekkers) only. Admin and Staff cannot register."""

    def post(self):
        data = request.get_json() or {}
        name = data.get('name')
        email = data.get('email')
        phone = data.get('phone')
        password = data.get('password')

        if not all([name, email, password]):
            return {'message': 'Name, email and password are required'}, 400

        # Backend validation
        if len(name.strip()) < 2:
            return {'message': 'Name must be at least 2 characters long'}, 400
        if not re.match(r'^[^\s@]+@[^\s@]+\.[^\s@]+$', email):
            return {'message': 'Please enter a valid email address'}, 400
        if len(password) < 6:
            return {'message': 'Password must be at least 6 characters long'}, 400

        if user_datastore.find_user(email=email):
            return {'message': 'User with this email already exists'}, 400

        # Get or create the trekker role
        trekker_role = Role.query.filter_by(name='user').first()
        if not trekker_role:
            trekker_role = Role(name='user', description='Trekker (User)')
            db.session.add(trekker_role)
            db.session.commit()

        # Create the trekker account
        user_datastore.create_user(
            email=email,
            password=hash_password(password),
            name=name.strip(),
            phone=phone,
            active=True,
            fs_uniquifier=str(uuid.uuid4()),
            roles=[trekker_role]
        )
        db.session.commit()

        return {'message': 'Registered successfully. You can now login.'}, 201


class LogoutResource(Resource):
    def post(self):
        logout_user()
        return {'message': 'Successfully logged out'}, 200
