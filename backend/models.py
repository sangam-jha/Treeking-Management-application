from database import db
from flask_security import UserMixin, RoleMixin
from datetime import datetime, date

# ---------------------------------------------------------------------------
# Flask-Security-Too association table (unified user model for all roles)
# ---------------------------------------------------------------------------
roles_users = db.Table(
    'roles_users',
    db.Column('user_id', db.Integer(), db.ForeignKey('user.id', ondelete='CASCADE')),
    db.Column('role_id', db.Integer(), db.ForeignKey('role.id', ondelete='CASCADE'))
)

class Role(db.Model, RoleMixin):
    __tablename__ = 'role'
    id = db.Column(db.Integer(), primary_key=True)
    name = db.Column(db.String(80), unique=True, nullable=False)  # 'admin', 'staff', 'user'
    description = db.Column(db.String(255))

class User(db.Model, UserMixin):
    """
    Unified user model for all three roles (Admin / Trek Staff / Trekker).
    Role-specific behaviour is attached via roles + profile tables.
    """
    __tablename__ = 'user'
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    active = db.Column(db.Boolean(), default=True)
    fs_uniquifier = db.Column(db.String(255), unique=True, nullable=False)

    # Common profile fields (trekkers and staff both have a name / contact)
    name = db.Column(db.String(150), nullable=False)
    phone = db.Column(db.String(20), nullable=True)

    # Admin can deactivate or blacklist users / staff
    is_blacklisted = db.Column(db.Boolean(), default=False)

    # Relationships
    roles = db.relationship('Role', secondary=roles_users, backref=db.backref('users', lazy='dynamic'))
    staff_profile = db.relationship('StaffProfile', back_populates='user', uselist=False, cascade="all, delete-orphan")
    bookings = db.relationship('Booking', backref='user', cascade="all, delete-orphan")
    notifications = db.relationship('Notification', backref='user', cascade="all, delete-orphan")

    def role_name(self):
        """Return the single role name of this user ('admin', 'staff' or 'user')."""
        return self.roles[0].name if self.roles else None

class StaffProfile(db.Model):
    """Details of a staff member created by the Admin."""
    __tablename__ = 'staff_profile'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id', ondelete='CASCADE'), unique=True, nullable=False)

    contact = db.Column(db.String(100), nullable=True)  # Contact details
    status = db.Column(db.String(50), default='Active')  # 'Active' / 'Inactive'

    user = db.relationship('User', back_populates='staff_profile')
    # Treks assigned to this staff member (Trek.assigned_staff_id -> StaffProfile.id)
    assigned_treks = db.relationship('Trek', back_populates='assigned_staff')

class Trek(db.Model):
    """
    A trekking event created and managed by the Admin.
    Status flow: Pending -> Approved -> Open -> Closed / Completed
    """
    __tablename__ = 'trek'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    location = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=True)  # Instructions / details sent in reminders

    difficulty = db.Column(db.String(20), nullable=False)  # 'Easy' / 'Moderate' / 'Hard'
    duration_days = db.Column(db.Integer, nullable=False)
    available_slots = db.Column(db.Integer, nullable=False, default=0)

    assigned_staff_id = db.Column(db.Integer, db.ForeignKey('staff_profile.id', ondelete='SET NULL'), nullable=True)
    status = db.Column(db.String(50), default='Pending')  # Pending / Approved / Open / Closed / Completed

    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    assigned_staff = db.relationship('StaffProfile', back_populates='assigned_treks')
    bookings = db.relationship('Booking', back_populates='trek', cascade="all, delete-orphan")

class Booking(db.Model):
    """A record of a user (trekker) booking a trek."""
    __tablename__ = 'booking'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id', ondelete='CASCADE'), nullable=False)
    trek_id = db.Column(db.Integer, db.ForeignKey('trek.id', ondelete='CASCADE'), nullable=False)

    booking_date = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(50), default='Booked')  # Booked / Cancelled / Completed
    payment_status = db.Column(db.String(50), default='Unpaid')  # 'Unpaid' / 'Paid'

    trek = db.relationship('Trek', back_populates='bookings')

class Notification(db.Model):
    """In-app notification (booking confirmations, export alerts, reminders...)."""
    __tablename__ = 'notification'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id', ondelete='CASCADE'), nullable=False)
    message = db.Column(db.String(500), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_read = db.Column(db.Boolean, default=False)
