import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import os
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

def send_email(to_email, subject, body, is_html=False):
    """
    Sends an email using SMTP. If SMTP server is not available or connection fails,
    saves the email content to a log file (sent_emails.log) for local
    development validation.
    """
    from app import current_app_context
    app_config = current_app_context().config if current_app_context else None

    # Defaults if app context is missing
    mail_server = getattr(app_config, 'MAIL_SERVER', 'localhost')
    mail_port = getattr(app_config, 'MAIL_PORT', 8025)
    mail_use_tls = getattr(app_config, 'MAIL_USE_TLS', False)
    mail_username = getattr(app_config, 'MAIL_USERNAME', None)
    mail_password = getattr(app_config, 'MAIL_PASSWORD', None)
    mail_sender = getattr(app_config, 'MAIL_DEFAULT_SENDER', 'noreply@trekapp.com')

    msg = MIMEMultipart()
    msg['From'] = mail_sender
    msg['To'] = to_email
    msg['Subject'] = subject

    if is_html:
        msg.attach(MIMEText(body, 'html'))
    else:
        msg.attach(MIMEText(body, 'plain'))

    try:
        # Attempt standard SMTP connection
        server = smtplib.SMTP(mail_server, mail_port, timeout=5)
        if mail_use_tls:
            server.starttls()
        if mail_username and mail_password:
            server.login(mail_username, mail_password)
        server.sendmail(mail_sender, to_email, msg.as_string())
        server.quit()
        logger.info(f"Email sent successfully to {to_email}")
        return True
    except Exception as e:
        # Fallback to local log file if SMTP fails (useful for local demo)
        log_dir = os.path.dirname(os.path.abspath(__file__))
        log_path = os.path.join(log_dir, 'sent_emails.log')

        with open(log_path, 'a', encoding='utf-8') as f:
            f.write(f"\n{'='*50}\n")
            f.write(f"TIMESTAMP: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"TO: {to_email}\n")
            f.write(f"FROM: {mail_sender}\n")
            f.write(f"SUBJECT: {subject}\n")
            f.write(f"TYPE: {'HTML' if is_html else 'PLAIN'}\n")
            f.write(f"BODY:\n{body}\n")
            f.write(f"{'='*50}\n")

        logger.warning(f"SMTP failed ({e}). Email content written to local debug log: {log_path}")
        return False
