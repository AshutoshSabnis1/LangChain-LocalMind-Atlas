import random  # used to generate OTP
import smtplib  # used to send email
from email.message import EmailMessage  # used to build email content

from config import SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASS, SMTP_FROM  # SMTP settings


def generate_otp():  # generate a 6-digit OTP
    return str(random.randint(100000, 999999))  # return OTP as text


def send_otp_email(to_email: str, otp: str):  # send OTP to the user's email
    if not SMTP_USER or not SMTP_PASS:  # check SMTP credentials
        raise ValueError("SMTP_USER and SMTP_PASS must be set in .env")  # error if missing

    msg = EmailMessage()  # create email object
    msg["Subject"] = "LocalMind Atlas Login OTP"  # email subject
    msg["From"] = SMTP_FROM  # sender email
    msg["To"] = to_email  # recipient email
    msg.set_content(f"Your OTP is: {otp}\n\nUse this OTP to log in to LocalMind Atlas.")  # body

    if SMTP_PORT == 465:  # SSL SMTP port
        server = smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT)  # secure connection
    else:  # normal SMTP port
        server = smtplib.SMTP(SMTP_HOST, SMTP_PORT)  # normal connection

    with server as s:  # open connection safely
        if SMTP_PORT != 465:  # if not SSL
            s.starttls()  # upgrade to TLS
        s.login(SMTP_USER, SMTP_PASS)  # log in
        s.send_message(msg)  # send email