import os
import sys
import csv
import logging
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor

# Ensure this file's own directory (backend/) is on the import path so tasks
# can always do `from app import app` regardless of the working directory
# the worker was launched from (a known Windows quirk).
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from celery import Celery
from celery.schedules import crontab
from config import Config
from mail import send_email

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Celery app is configured directly from Config's class attributes (a plain
# Python class, no Flask app instance required) right here at import time.
# Whichever process imports this module - the Flask app,
# `celery -A celery_app.celery worker` or `celery -A celery_app.celery beat` -
# gets the exact same broker/backend/schedule immediately.
# ---------------------------------------------------------------------------
celery = Celery(
    'trekking_management',
    broker=Config.CELERY_BROKER_URL,
    backend=Config.CELERY_RESULT_BACKEND,
)
celery.conf.update(
    timezone=Config.CELERY_TIMEZONE,
    broker_connection_retry_on_startup=True,
    # Fail fast instead of hanging a Flask request if Redis is unreachable
    broker_transport_options={'socket_connect_timeout': 5, 'socket_timeout': 5},
    # Scheduled jobs run automatically by `celery -A celery_app.celery beat`
    beat_schedule={
        'daily-trek-reminders': {
            'task': 'celery_app.daily_reminders_task',
            'schedule': crontab(hour=9, minute=0),  # every day at 9:00 AM
        },
        'monthly-trekking-report': {
            'task': 'celery_app.monthly_report_task',
            'schedule': crontab(hour=6, minute=0, day_of_month=1),  # 1st of month, 6 AM
        },
    },
)

# Fallback executor: if Celery can't reach Redis to enqueue a task (broker
# down, worker not running), the user should still get their result.
# run_async_task() tries the real Celery queue first; if that raises, it runs
# the task's underlying function directly in a local background thread.
_executor = ThreadPoolExecutor(max_workers=4)


def run_async_task(task_obj, *args, **kwargs):
    try:
        task_obj.delay(*args, **kwargs)
        logger.info(f"Task {task_obj.name} queued via Celery/Redis.")
    except Exception as e:
        logger.warning(
            f"Could not queue '{task_obj.name}' via Celery ({e}). "
            f"Running it directly in a local background thread instead."
        )
        _executor.submit(task_obj.run, *args, **kwargs)


# ----------------- BACKGROUND TASKS -----------------

@celery.task(name='celery_app.daily_reminders_task')
def daily_reminders_task():
    """
    Scheduled job - runs daily at 9:00 AM (or triggered manually by Admin).
    Sends reminders to users with active bookings on treks starting within
    the next 3 days, including the trek start date and instructions.
    """
    from app import app
    with app.app_context():
        from database import db
        from models import Trek, Booking, Notification

        today = date_today()
        three_days_later = today + timedelta(days=3)

        # Open/Approved treks starting in the next 3 days
        upcoming_treks = Trek.query.filter(
            Trek.status.in_(['Approved', 'Open']),
            Trek.start_date >= today,
            Trek.start_date <= three_days_later
        ).all()

        reminders_sent = 0

        for trek in upcoming_treks:
            # Active bookings for this trek
            active_bookings = Booking.query.filter_by(trek_id=trek.id, status='Booked').all()

            for booking in active_bookings:
                user = booking.user
                subject = f"Reminder: Your trek '{trek.name}' starts soon!"
                body = (
                    f"Hello {user.name},\n\n"
                    f"This is a reminder for your upcoming trek.\n\n"
                    f"Trek Name   : {trek.name}\n"
                    f"Location    : {trek.location}\n"
                    f"Start Date  : {trek.start_date.strftime('%Y-%m-%d')}\n"
                    f"End Date    : {trek.end_date.strftime('%Y-%m-%d')}\n"
                    f"Difficulty  : {trek.difficulty}\n"
                    f"Duration    : {trek.duration_days} day(s)\n\n"
                    f"Instructions:\n{trek.description or 'Carry water, snacks and proper trekking shoes.'}\n\n"
                    f"Please report on time. Wishing you a safe and wonderful trek!\n\n"
                    f"Best regards,\nTrekking Management Team"
                )
                send_email(user.email, subject, body)

                # In-app notification as well
                notif = Notification(
                    user_id=user.id,
                    message=(
                        f"Reminder: Your trek '{trek.name}' starts on "
                        f"{trek.start_date.strftime('%Y-%m-%d')}. Check your email for instructions."
                    )
                )
                db.session.add(notif)
                reminders_sent += 1

        db.session.commit()
        return f"Daily reminder scan complete. Sent {reminders_sent} reminders."


@celery.task(name='celery_app.monthly_report_task')
def monthly_report_task():
    """
    Scheduled job - runs on the 1st of every month at 6:00 AM.
    Generates an HTML trekking activity report for the Admin (number of treks
    conducted, users participated, popular treks) and sends it via email.
    """
    from app import app
    with app.app_context():
        from database import db
        from models import Trek, Booking, User, Role, Notification

        # Calculate start and end date of last month
        today = datetime.utcnow()
        first_day_this_month = today.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        last_day_prev_month = first_day_this_month - timedelta(seconds=1)
        first_day_prev_month = last_day_prev_month.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

        # 1. Treks conducted (Completed) whose end date fell in the previous month
        treks_conducted = Trek.query.filter(
            Trek.status == 'Completed',
            Trek.end_date >= first_day_prev_month.date(),
            Trek.end_date <= last_day_prev_month.date()
        ).all()

        trek_ids = [t.id for t in treks_conducted]

        # 2. Users participated (distinct users with bookings on those treks)
        participated_users = set()
        if trek_ids:
            rows = Booking.query.filter(
                Booking.trek_id.in_(trek_ids),
                Booking.status.in_(['Booked', 'Completed'])
            ).all()
            participated_users = {b.user_id for b in rows}

        # 3. Popular treks of the month (most bookings created last month)
        popular_treks = []
        if trek_ids:
            month_bookings = Booking.query.filter(
                Booking.trek_id.in_(trek_ids),
                Booking.status != 'Cancelled',
                Booking.booking_date >= first_day_prev_month,
                Booking.booking_date <= last_day_prev_month
            ).all()
            counts = {}
            for b in month_bookings:
                counts[b.trek_id] = counts.get(b.trek_id, 0) + 1
            popular_treks = sorted(counts.items(), key=lambda kv: kv[1], reverse=True)[:5]

        # Retrieve Admin email address
        admin_role = Role.query.filter_by(name='admin').first()
        admin_users = admin_role.users.all() if admin_role else []
        admin_emails = [admin.email for admin in admin_users]

        # Popular treks table rows (HTML)
        popular_rows = ""
        for trek_id, count in popular_treks:
            trek = Trek.query.get(trek_id)
            if trek:
                popular_rows += f"<tr><td>{trek.name}</td><td>{trek.location}</td><td>{count}</td></tr>"
        if not popular_rows:
            popular_rows = "<tr><td colspan='3'>No bookings recorded last month.</td></tr>"

        # Generate HTML report
        html_report = f"""
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; color: #333; line-height: 1.6; }}
                .container {{ max-width: 600px; margin: 0 auto; padding: 20px; border: 1px solid #ddd; border-radius: 8px; }}
                h2 {{ color: #2C3E50; border-bottom: 2px solid #2C3E50; padding-bottom: 10px; }}
                table {{ width: 100%; border-collapse: collapse; margin-top: 20px; }}
                th, td {{ border: 1px solid #ddd; padding: 12px; text-align: left; }}
                th {{ background-color: #f4f6f7; color: #2C3E50; }}
                .highlight {{ font-weight: bold; color: #27AE60; }}
            </style>
        </head>
        <body>
            <div class="container">
                <h2>Monthly Trekking Activity Report</h2>
                <p>Dear Admin,</p>
                <p>Please find below the consolidated trekking activities for the period
                   <b>{first_day_prev_month.strftime('%Y-%m-%d')}</b> to <b>{last_day_prev_month.strftime('%Y-%m-%d')}</b>:</p>

                <table>
                    <tr><th>Metric</th><th>Count</th></tr>
                    <tr><td>Treks Conducted (Completed)</td><td>{len(treks_conducted)}</td></tr>
                    <tr><td>Users Participated</td><td class="highlight">{len(participated_users)}</td></tr>
                </table>

                <h3 style="color:#2C3E50;">Popular Treks (by bookings last month)</h3>
                <table>
                    <tr><th>Trek Name</th><th>Location</th><th>Bookings</th></tr>
                    {popular_rows}
                </table>

                <p>Thank you for using the Trekking Management Application.</p>
                <hr>
                <p style="font-size: 0.8em; color: #7f8c8d;">This is an automated system-generated report.</p>
            </div>
        </body>
        </html>
        """

        for email in admin_emails:
            send_email(
                to_email=email,
                subject=f"Trekking Portal Monthly Activity Report - {first_day_prev_month.strftime('%B %Y')}",
                body=html_report,
                is_html=True
            )

        # Also save the report as a standalone HTML file and notify the Admin
        # with a clickable "View Report" link inside the application.
        report_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static', 'reports')
        os.makedirs(report_dir, exist_ok=True)

        import uuid
        report_filename = f"monthly_report_{first_day_prev_month.strftime('%Y_%m')}_{uuid.uuid4().hex[:8]}.html"
        report_path = os.path.join(report_dir, report_filename)
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write(html_report)

        for admin in admin_users:
            notif = Notification(
                user_id=admin.id,
                message=(
                    f"Monthly trekking activity report for {first_day_prev_month.strftime('%B %Y')} is ready. "
                    f"View it here: /static/reports/{report_filename}"
                )
            )
            db.session.add(notif)
        db.session.commit()

        return f"Sent monthly reports to {len(admin_emails)} admin account(s)."


@celery.task(name='celery_app.export_bookings_csv_task')
def export_bookings_csv_task(user_id):
    """
    User triggered async job - exports the user's complete trekking history
    (bookings) as a CSV file. A notification (with download link) and an
    email alert are sent once the export is done.
    """
    from app import app
    with app.app_context():
        from database import db
        from models import User, Booking, Notification

        user = User.query.get(user_id)
        if not user:
            return f"Error: User with ID {user_id} not found."

        bookings = Booking.query.filter_by(user_id=user_id).all()

        # Ensure export directory exists (served by Flask at /static/exports/<filename>)
        export_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static', 'exports')
        os.makedirs(export_dir, exist_ok=True)

        import uuid
        filename = f"bookings_export_{user_id}_{uuid.uuid4().hex}.csv"
        filepath = os.path.join(export_dir, filename)

        # Write CSV (columns as per requirement)
        with open(filepath, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(['User ID', 'Trek Name', 'Location', 'Booking Status', 'Booking Date', 'Trek Start Date', 'Trek End Date'])
            for b in bookings:
                writer.writerow([
                    user.id,
                    b.trek.name,
                    b.trek.location,
                    b.status,
                    b.booking_date.strftime('%Y-%m-%d %H:%M:%S'),
                    b.trek.start_date.strftime('%Y-%m-%d'),
                    b.trek.end_date.strftime('%Y-%m-%d'),
                ])

        # In-app notification with a direct download link (the alert when done)
        notification = Notification(
            user_id=user.id,
            message=f"Your trekking history CSV export is ready. Download it here: /static/exports/{filename}"
        )
        db.session.add(notification)
        db.session.commit()

        # Email alert
        subject = "Trekking App - Booking History Export Complete"
        body = (
            f"Hello {user.name},\n\n"
            f"Your trekking history CSV export has been generated successfully.\n"
            f"File Name: {filename}\n\n"
            f"You can download it from your dashboard notification bell.\n\n"
            f"Best regards,\nTrekking Management Team"
        )
        send_email(user.email, subject, body)

        return f"Exported {len(bookings)} bookings to {filename}"


def date_today():
    """Current date (helper kept simple for readability)."""
    from datetime import date
    return date.today()
