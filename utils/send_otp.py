# utils/send_otp.py
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import os
from dotenv import load_dotenv

load_dotenv()

def send_otp(email, otp):
    sender_email = os.getenv("MAIL_USERNAME")
    sender_password = os.getenv("MAIL_PASSWORD")

    if not sender_email or not sender_password:
        # For testing without real email (prints OTP in console)
        print(f"\nOTP for {email}: {otp} (Email not configured - check terminal)\n")
        return

    try:
        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        server.login(sender_email, sender_password)

        msg = MIMEMultipart()
        msg["From"] = sender_email
        msg["To"] = email
        msg["Subject"] = "Your Hospital Login OTP"

        body = f"""
        <h2>Welcome to Hospital Management System</h2>
        <p>Your OTP is: <b style="font-size: 20px;">{otp}</b></p>
        <p>Valid for 10 minutes.</p>
        """
        msg.attach(MIMEText(body, "html"))

        server.send_message(msg)
        server.quit()
        print(f"OTP sent to {email}")
    except Exception as e:
        print(f"Failed to send email: {e}")
        print(f"OTP (fallback): {otp}")