import smtplib
import ssl
from email.message import EmailMessage

from flask import current_app


class EmailDeliveryError(Exception):
    pass


def send_otp_email(email, code):
    host = current_app.config["SMTP_HOST"]
    port = current_app.config["SMTP_PORT"]
    username = current_app.config["SMTP_USER"]
    password = current_app.config["SMTP_PASSWORD"]
    sender = current_app.config["EMAIL_FROM"]

    if not all((host, port, username, password, sender)):
        raise EmailDeliveryError("SMTP settings are incomplete.")

    message = EmailMessage()
    message["Subject"] = "رمز تأكيد البريد الإلكتروني في TECHORA"
    message["From"] = f"TECHORA <{sender}>"
    message["To"] = email
    message.set_content(
        f"رمز تأكيد بريدك في TECHORA هو: {code}\n"
        "الرمز صالح لمدة 10 دقائق. لا تشاركه مع أي شخص."
    )

    try:
        with smtplib.SMTP(host, port, timeout=10) as server:
            server.ehlo()
            server.starttls(context=ssl.create_default_context())
            server.ehlo()
            server.login(username, password)
            refused = server.send_message(message)
            if refused:
                raise EmailDeliveryError("SMTP server refused the recipient.")
    except (OSError, smtplib.SMTPException) as error:
        raise EmailDeliveryError("SMTP email delivery failed.") from error
