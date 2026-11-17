from flask import request
from flask_restful import Resource
from flask_security import auth_required, current_user
from database import db
from models import Notification

class UserNotificationsResource(Resource):
    @auth_required('token')
    def get(self):
        notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.created_at.desc()).all()
        result = []
        for notif in notifications:
            result.append({
                'id': notif.id,
                'message': notif.message,
                'created_at': notif.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                'is_read': notif.is_read
            })
        return result, 200

class UserNotificationReadResource(Resource):
    @auth_required('token')
    def put(self, notification_id):
        notif = Notification.query.filter_by(id=notification_id, user_id=current_user.id).first()
        if not notif:
            return {'message': 'Notification not found'}, 404

        notif.is_read = True
        db.session.commit()
        return {'message': 'Notification marked as read'}, 200
