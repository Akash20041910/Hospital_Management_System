import os
from dotenv import load_dotenv
load_dotenv()

class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "your-secret-key-here")
    SQLALCHEMY_DATABASE_URI = "sqlite:///hospital.db"  # Change to PostgreSQL in production
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    MAIL_USERNAME = os.getenv("MAIL_USERNAME")
    MAIL_PASSWORD = os.getenv("MAIL_PASSWORD")
    ENCRYPTION_KEY = os.getenv("ENCRYPTION_KEY")  # 32 bytes for AES-256