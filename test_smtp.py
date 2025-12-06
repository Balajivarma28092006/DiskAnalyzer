#!/usr/bin/env python3
"""
Test SMTP Email Functionality
"""

import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText


def test_email():
    # Get configuration from environment
    sender_email = os.getenv("SMTP_SENDER_EMAIL")
    receiver_email = os.getenv("SMTP_RECEIVER_EMAIL")
    password = os.getenv("SMTP_PASSWORD")
    smtp_server = os.getenv("SMTP_SERVER", "smtp.gmail.com")
    smtp_port = int(os.getenv("SMTP_PORT", "587"))

    if not all([sender_email, receiver_email, password]):
        print("Error: Set environment variables first:")
        print("export SMTP_SENDER_EMAIL=your_email@gmail.com")
        print("export SMTP_RECEIVER_EMAIL=recipient@example.com")
        print("export SMTP_PASSWORD=your_app_password")
        return False

    # Create the email
    msg = MIMEMultipart()
    msg["From"] = sender_email
    msg["To"] = receiver_email
    msg["Subject"] = "Disk Monitor - Test Email"

    body = """This is a test email from the Disk Usage Monitor.

If you received this, SMTP email notifications are working correctly.

System: Linux/WSL
Script: test_smtp.py
"""
    msg.attach(MIMEText(body, "plain"))

    try:
        # Connect to SMTP server
        with smtplib.SMTP(smtp_server, smtp_port) as server:
            server.starttls()  # Secure the connection
            server.login(sender_email, password)
            server.sendmail(sender_email, receiver_email, msg.as_string())

        print("Test email sent successfully!")
        print(f"From: {sender_email}")
        print(f"To: {receiver_email}")
        return True

    except Exception as e:
        print(f"Failed to send email: {e}")
        return False


if __name__ == "__main__":
    print("Testing SMTP email functionality...")
    success = test_email()
    exit(0 if success else 1)
