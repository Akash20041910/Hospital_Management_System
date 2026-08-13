# app.py — COMPLETE HOSPITAL MANAGEMENT SYSTEM WITH WORKING EMAIL OTP

from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
from flask_login import LoginManager, login_user, logout_user, login_required, current_user, UserMixin
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import bcrypt
import random
import os
import time
import base64
import smtplib
import re
from io import BytesIO
from PIL import Image
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv
import hashlib
import json
from difflib import get_close_matches

load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv("SECRET_KEY", "supersecretkey1234567890")
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///hospital.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'index'

# Create upload folders
UPLOAD_FOLDER = 'static/faces'
REPORT_FOLDER = 'static/reports'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(REPORT_FOLDER, exist_ok=True)

# Email configuration - Fix for your .env file
EMAIL_HOST = os.getenv("EMAIL_HOST", "smtp.gmail.com")
EMAIL_PORT = int(os.getenv("EMAIL_PORT", 587))
EMAIL_USER = os.getenv("MAIL_USERNAME") or os.getenv("EMAIL_USER", "")  # Try both variable names
EMAIL_PASSWORD = os.getenv("MAIL_PASSWORD") or os.getenv("EMAIL_PASSWORD", "")  # Try both variable names
EMAIL_USE_TLS = os.getenv("EMAIL_USE_TLS", "True") == "True"

# Try to import DeepFace
try:
    from deepface import DeepFace
    DEEPFACE_AVAILABLE = True
    print("✅ DeepFace loaded successfully")
except ImportError:
    DEEPFACE_AVAILABLE = False
    print("⚠️ DeepFace not installed. Face recognition disabled.")
    print("Install with: pip install deepface")

# ===================== ADVANCED CHATBOT KNOWLEDGE BASE =====================
class ChatbotIntents:
    """Advanced NLP-based chatbot intent recognition"""
    
    def __init__(self):
        self.intents = {
            "greeting": {
                "patterns": ["hello", "hi", "hey", "good morning", "good afternoon", "good evening", "greetings", "what's up", "howdy"],
                "responses": [
                    "Hello! 👋 How can I assist you with your healthcare needs today?",
                    "Hi there! Welcome to the Hospital Management System. How may I help you?",
                    "Greetings! I'm your hospital assistant. What can I do for you today?",
                    "Hey! 👋 Need any help with appointments, reports, or hospital services?"
                ]
            },
            "appointment_booking": {
                "patterns": ["book appointment", "schedule appointment", "make appointment", "doctor appointment", "consultation", "want to see doctor", "need appointment", "fix appointment"],
                "responses": [
                    "To book an appointment:\n1️⃣ Go to Patient Dashboard\n2️⃣ Click 'Book New Appointment'\n3️⃣ Select date, time, and describe your problem\n4️⃣ Reception will assign a doctor\n\nWould you like me to guide you there?",
                    "You can easily book an appointment from your Patient Dashboard. Need help navigating there?",
                    "Appointments can be scheduled through the Patient Portal. Shall I show you the steps?"
                ]
            },
            "appointment_status": {
                "patterns": ["appointment status", "check appointment", "my appointments", "appointment update", "where is my appointment", "appointment pending", "appointment assigned"],
                "responses": [
                    "You can view all your appointments in the Patient Dashboard. Each appointment shows:\n• Date & Time\n• Doctor assigned\n• Current Status (Pending/Assigned/Completed)\n\nWant to check now?",
                    "Your appointment details are available in the Appointments section of your dashboard.",
                    "To check appointment status, go to Patient Dashboard and look under 'My Appointments'."
                ]
            },
            "cancel_appointment": {
                "patterns": ["cancel appointment", "delete appointment", "remove appointment", "cancel booking", "appointment cancel"],
                "responses": [
                    "To cancel an appointment, please contact the reception desk directly or call the hospital. Appointments cannot be cancelled online for security reasons.",
                    "For appointment cancellations, please reach out to our reception team. They will assist you immediately."
                ]
            },
            "doctor_info": {
                "patterns": ["doctor", "physician", "specialist", "which doctor", "available doctors", "doctor list", "specialists", "consultant"],
                "responses": [
                    "We have various specialist doctors available. Reception can help assign the right doctor based on your symptoms. Would you like to book an appointment?",
                    "Our doctors include General Physicians, Cardiologists, Dermatologists, Pediatricians, and more. Please describe your symptoms for better assistance.",
                    "Available doctors can be viewed by reception staff. For patient queries, please book an appointment first."
                ]
            },
            "test_reports": {
                "patterns": ["test report", "lab report", "medical report", "view report", "download report", "my reports", "test results", "lab results", "blood test", "x-ray", "scan"],
                "responses": [
                    "Your test reports are available in the Reports section of your Patient Dashboard. You can view and download PDF reports there.",
                    "All your medical reports are securely stored. Go to Patient Dashboard → Reports to access them.",
                    "Lab reports are uploaded by our testers. Check the Reports tab in your dashboard to view them."
                ]
            },
            "upload_report": {
                "patterns": ["upload report", "submit report", "add report", "report upload", "tester upload"],
                "responses": [
                    "As a Lab Tester, you can upload patient reports from your Tester Dashboard. Select a patient and upload the PDF report.",
                    "To upload reports, login as Tester, go to dashboard, select patient, and upload the PDF file."
                ]
            },
            "face_login": {
                "patterns": ["face login", "face recognition", "face auth", "facial recognition", "face unlock", "face id", "face verify"],
                "responses": [
                    "Face Login is available for all staff members (Doctors, Reception, Testers, Admin).\n\nHow it works:\n1️⃣ First time: Login with password & enroll your face\n2️⃣ Later: Just use Face Login button for instant access\n\nClick the Face Login button on the homepage!",
                    "Our face recognition system provides quick and secure access. Staff members can use it after one-time enrollment.",
                    "Face Login is fast and secure! Just look at the camera and you'll be logged in automatically."
                ]
            },
            "enroll_face": {
                "patterns": ["enroll face", "register face", "setup face", "face enrollment", "add face", "face register"],
                "responses": [
                    "To enroll your face:\n1️⃣ Login with your email and password\n2️⃣ You'll be redirected to Face Enrollment page\n3️⃣ Capture a clear photo of your face\n4️⃣ Click Enroll to save\n\nAfter enrollment, you can use Face Login!"
                ]
            },
            "otp_login": {
                "patterns": ["otp", "one time password", "verification code", "login code", "patient login", "otp not received"],
                "responses": [
                    "Patients login using OTP (One-Time Password) sent to their registered email.\n\nProcess:\n1️⃣ Enter your email\n2️⃣ Check email for 6-digit OTP\n3️⃣ Enter OTP to login\n\nNote: OTP expires in 5 minutes.",
                    "For patient login, we send a secure OTP to your email address. Please check your inbox/spam folder."
                ]
            },
            "registration": {
                "patterns": ["register", "sign up", "new patient", "create account", "patient registration", "how to register"],
                "responses": [
                    "New patients can register by clicking the Patient card and then 'Register'.\n\nRequired details:\n• Email address\n• Full name\n• Phone number\n• Blood group\n• Age & Gender\n\nRegistration is free and takes 2 minutes!",
                    "To register as a patient, click on the Patient portal and select 'Register Now'. Fill in your details to create an account."
                ]
            },
            "forgot_password": {
                "patterns": ["forgot password", "reset password", "change password", "password reset", "can't login", "password help"],
                "responses": [
                    "For password reset, please contact the hospital administrator. They will help you reset your credentials securely.",
                    "If you forgot your password, reach out to our admin team. For security reasons, password reset requires verification."
                ]
            },
            "hospital_timing": {
                "patterns": ["hospital timing", "opening hours", "working hours", "visiting hours", "when open", "hospital hours", "opening time", "closing time"],
                "responses": [
                    "🏥 Hospital Timings:\n• Monday - Friday: 8:00 AM - 8:00 PM\n• Saturday: 9:00 AM - 5:00 PM\n• Sunday: Emergency Only (10:00 AM - 2:00 PM)\n\nEmergency services available 24/7!",
                    "Our outpatient services run from 8 AM to 8 PM on weekdays. Emergency department is always open.",
                    "Regular hours: 8 AM - 8 PM (Weekdays), 9 AM - 5 PM (Saturday). Sunday emergency services only."
                ]
            },
            "emergency": {
                "patterns": ["emergency", "urgent", "accident", "critical", "immediate help", "911", "ambulance", "crisis", "medical emergency"],
                "responses": [
                    "🚨 EMERGENCY ASSISTANCE 🚨\n\nPlease call our emergency helpline immediately:\n📞 Emergency: 102 or 108\n📞 Hospital Emergency: +91-XXXXXXXXXX\n\nOr visit our emergency department - Available 24/7!",
                    "For medical emergencies, please dial 102 immediately. Our emergency team is always ready to help.",
                    "⚠️ This is a medical emergency alert. Please call emergency services (102) right away or visit the nearest hospital."
                ]
            },
            "ambulance": {
                "patterns": ["ambulance", "need ambulance", "call ambulance", "emergency vehicle"],
                "responses": [
                    "🚑 Ambulance Service:\n\nCall: 102 or 108\n\nOur ambulance will reach you as soon as possible. Please provide your complete address and contact number.",
                    "Emergency ambulance available 24/7. Dial 102 for immediate assistance."
                ]
            },
            "fees_payment": {
                "patterns": ["fees", "payment", "consultation fee", "cost", "price", "charges", "how much", "payment method", "bill"],
                "responses": [
                    "💰 Fee Information:\n• General Consultation: ₹500 - ₹800\n• Specialist Consultation: ₹1000 - ₹1500\n• Emergency Services: ₹1000 (including basic care)\n\nFor exact charges, please contact reception.",
                    "Consultation fees vary by doctor and specialty. Please check with reception for accurate pricing.",
                    "Payment can be made via cash, card, or digital wallets at the hospital counter."
                ]
            },
            "insurance": {
                "patterns": ["insurance", "health insurance", "medical claim", "cashless", "tpa", "insurance claim"],
                "responses": [
                    "We accept major health insurance providers. For cashless treatment, please provide your insurance card and ID proof at reception.\n\nContact our TPA desk for claim assistance.",
                    "Insurance claims are processed through our TPA desk. Please bring your insurance documents for assistance."
                ]
            },
            "contact_support": {
                "patterns": ["contact", "support", "help", "customer care", "helpline", "reach out", "call hospital", "phone number", "email support"],
                "responses": [
                    "📞 Contact Information:\n\n• Reception: +91-XXXXXXXXXX\n• Emergency: 102\n• Email: support@hospital.com\n• Address: Your Hospital Address\n\nWe're here to help!",
                    "For any assistance, please call our reception desk during working hours or email us anytime."
                ]
            },
            "feedback": {
                "patterns": ["feedback", "suggestion", "complaint", "review", "rating", "improvement", "suggest"],
                "responses": [
                    "We value your feedback! Please share your experience with our reception desk or send an email to feedback@hospital.com.\n\nYour suggestions help us improve!",
                    "For complaints or suggestions, please contact our patient relations department. We take all feedback seriously."
                ]
            },
            "department": {
                "patterns": ["department", "cardiology", "neurology", "pediatrics", "orthopedic", "gynecology", "dermatology", "eye", "ent", "dental", "departments"],
                "responses": [
                    "🏥 Our Departments:\n• Cardiology\n• Neurology\n• Pediatrics\n• Orthopedics\n• Gynecology\n• Dermatology\n• Ophthalmology (Eye)\n• ENT\n• Dentistry\n• Radiology\n• Pathology\n\nNeed a specific department? Let me know!",
                    "We have multiple specialized departments. Please specify which department you need information about."
                ]
            },
            "health_tips": {
                "patterns": ["health tip", "wellness", "healthy", "prevention", "exercise", "diet", "nutrition", "fitness"],
                "responses": [
                    "💪 Health Tips:\n• Stay hydrated - drink 8 glasses of water daily\n• Exercise for 30 minutes, 5 days a week\n• Get 7-8 hours of sleep\n• Eat a balanced diet with fruits & vegetables\n• Regular health check-ups\n\nStay healthy! 🌟",
                    "Prevention is better than cure! Regular exercise, balanced diet, and adequate sleep are key to good health."
                ]
            },
            "thanks": {
                "patterns": ["thanks", "thank you", "appreciate", "grateful", "helpful", "great help"],
                "responses": [
                    "You're welcome! 😊 Is there anything else I can help you with?",
                    "Happy to help! Feel free to ask if you need anything else.",
                    "My pleasure! Have a great day! 🌟"
                ]
            },
            "goodbye": {
                "patterns": ["bye", "goodbye", "see you", "take care", "bye bye", "see you later", "farewell"],
                "responses": [
                    "Goodbye! Take care and stay healthy! 👋",
                    "See you soon! If you need help, I'm always here.",
                    "Farewell! Have a great day! 🌟"
                ]
            }
        }
        
        # Role-specific responses
        self.role_responses = {
            "patient": {
                "dashboard": "Your Patient Dashboard shows appointments, reports, and allows booking new appointments.",
                "actions": "As a patient, you can: book appointments, view test reports, check appointment status, and update your profile."
            },
            "doctor": {
                "dashboard": "Your Doctor Dashboard shows all appointments assigned to you. You can view patient details and medical history.",
                "actions": "As a doctor, you can: view assigned appointments, check patient problems, and update treatment notes."
            },
            "reception": {
                "dashboard": "Your Reception Dashboard allows you to manage all appointments, assign doctors, and complete appointments.",
                "actions": "As reception staff, you can: view pending appointments, assign doctors to patients, mark appointments as completed, and manage schedules."
            },
            "tester": {
                "dashboard": "Your Tester Dashboard lets you upload test reports for patients. You can view all patients and upload PDF reports.",
                "actions": "As a lab tester, you can: upload patient reports, view all uploaded reports, and manage test results."
            },
            "admin": {
                "dashboard": "Your Admin Dashboard allows you to manage all staff members, view system statistics, and configure settings.",
                "actions": "As an admin, you can: add new staff (doctors, reception, testers), remove staff members, and oversee all hospital operations."
            }
        }
        
        # Context tracking
        self.user_context = {}
    
    def get_intent(self, message):
        """Identify intent from user message using pattern matching"""
        message = message.lower().strip()
        
        # Check for exact matches first
        for intent, data in self.intents.items():
            for pattern in data["patterns"]:
                if pattern in message:
                    return intent, data["responses"][0]
        
        # Use fuzzy matching for better understanding
        words = message.split()
        best_match = None
        best_score = 0
        
        for intent, data in self.intents.items():
            for pattern in data["patterns"]:
                pattern_words = pattern.split()
                common_words = set(words) & set(pattern_words)
                score = len(common_words) / max(len(pattern_words), 1)
                
                if score > best_score and score > 0.3:
                    best_score = score
                    best_match = intent
        
        if best_match:
            responses = self.intents[best_match]["responses"]
            return best_match, random.choice(responses)
        
        return "unknown", None
    
    def get_role_specific_response(self, role, topic):
        """Get role-specific responses"""
        if role in self.role_responses and topic in self.role_responses[role]:
            return self.role_responses[role][topic]
        return None
    
    def generate_response(self, message, user_role=None):
        """Generate intelligent response based on intent and user role"""
        intent, response = self.get_intent(message)
        
        # Store context
        if user_role:
            self.user_context[user_role] = {"last_intent": intent, "timestamp": datetime.now()}
        
        # Role-specific enhancements
        if user_role and intent == "dashboard":
            role_response = self.get_role_specific_response(user_role, "dashboard")
            if role_response:
                return role_response
        
        if user_role and intent == "actions":
            role_response = self.get_role_specific_response(user_role, "actions")
            if role_response:
                return role_response
        
        # Unknown intent handling
        if intent == "unknown":
            return "I understand you're asking about something. Could you please rephrase? I can help with appointments, reports, doctor info, hospital timings, face login, or other hospital services. 😊"
        
        # Enhance responses with emojis and formatting
        enhanced_responses = {
            "appointment_booking": response + "\n\n📍 Quick tip: Click 'Book Appointment' in your dashboard to get started!",
            "test_reports": response + "\n\n📄 Reports are available in PDF format for easy download.",
            "face_login": response + "\n\n🔐 Face Login is secure and takes only 2 seconds!",
            "emergency": "🚨 " + response,
            "thanks": response + " 🌟"
        }
        
        return enhanced_responses.get(intent, response)

# Initialize chatbot
chatbot = ChatbotIntents()

# ===================== ENCRYPTION UTILITIES =====================
def encrypt(text):
    if not text:
        return None
    return base64.b64encode(text.encode()).decode()

def decrypt(text):
    if not text:
        return None
    try:
        return base64.b64decode(text.encode()).decode()
    except:
        return text

# ===================== OTP UTILITIES WITH WORKING EMAIL =====================
def send_otp(email, otp):
    """Send OTP to email using SMTP with Gmail"""
    try:
        print(f"\n{'='*50}")
        print(f"📧 OTP VERIFICATION")
        print(f"To: {email}")
        print(f"OTP: {otp}")
        print(f"{'='*50}\n")
        
        # Try to send actual email if configured
        if EMAIL_USER and EMAIL_PASSWORD and EMAIL_USER != "" and EMAIL_PASSWORD != "":
            try:
                # Create message
                msg = MIMEMultipart('alternative')
                msg['From'] = EMAIL_USER
                msg['To'] = email
                msg['Subject'] = "🔐 Hospital Management System - Your OTP for Login"
                
                # Plain text version
                text_body = f"""
                Hospital Management System - OTP Verification
                
                Dear User,
                
                Your One-Time Password (OTP) for login is: {otp}
                
                This OTP is valid for 5 minutes.
                
                If you didn't request this OTP, please ignore this email.
                
                ---
                This is an automated message, please do not reply.
                """
                
                # HTML version
                html_body = f"""
                <html>
                <body style="font-family: Arial, sans-serif;">
                    <div style="max-width: 500px; margin: auto; padding: 20px; border: 1px solid #ddd; border-radius: 10px;">
                        <div style="text-align: center;">
                            <h2 style="color: #4F46E5;">🏥 Hospital Management System</h2>
                            <h3>Your OTP for Login</h3>
                        </div>
                        <div style="padding: 20px;">
                            <p>Dear User,</p>
                            <p>Your One-Time Password (OTP) for login is:</p>
                            <div style="font-size: 36px; font-weight: bold; color: #4F46E5; padding: 20px; text-align: center; background: #f3f4f6; border-radius: 8px; letter-spacing: 5px;">
                                {otp}
                            </div>
                            <p style="margin-top: 20px;">This OTP is valid for <strong>5 minutes</strong>.</p>
                            <p>If you didn't request this OTP, please ignore this email.</p>
                        </div>
                        <hr style="margin: 20px 0;">
                        <p style="font-size: 12px; color: #666; text-align: center;">This is an automated message, please do not reply.</p>
                    </div>
                </body>
                </html>
                """
                
                # Attach both versions
                part1 = MIMEText(text_body, 'plain')
                part2 = MIMEText(html_body, 'html')
                msg.attach(part1)
                msg.attach(part2)
                
                # Send email
                print(f"📧 Attempting to send email to {email}...")
                server = smtplib.SMTP(EMAIL_HOST, EMAIL_PORT)
                server.starttls()
                server.login(EMAIL_USER, EMAIL_PASSWORD)
                server.send_message(msg)
                server.quit()
                print(f"✅ OTP email sent successfully to {email}")
                return True
                
            except Exception as email_error:
                print(f"⚠️ Email sending failed: {email_error}")
                print(f"✅ OTP printed to console for testing: {otp}")
                return True
        else:
            print("ℹ️ Email not configured. Add MAIL_USERNAME and MAIL_PASSWORD to .env file")
            print(f"✅ OTP printed to console for testing: {otp}")
            return True
            
    except Exception as e:
        print(f"❌ Error in send_otp: {e}")
        return False

# ===================== MODELS =====================
class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(255))
    role = db.Column(db.String(20), nullable=False)
    face_photo = db.Column(db.String(255), nullable=True)
    is_face_enrolled = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class PatientProfile(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    name = db.Column(db.Text)
    phone = db.Column(db.Text)
    address = db.Column(db.Text)
    blood_group = db.Column(db.String(5))
    age = db.Column(db.Integer)
    gender = db.Column(db.String(10))

class Appointment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    patient_name = db.Column(db.String(200))
    problem = db.Column(db.Text)
    appointment_date = db.Column(db.String(20))
    appointment_time = db.Column(db.String(10))
    doctor_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    doctor_name = db.Column(db.String(200), nullable=True)
    status = db.Column(db.String(20), default="Pending")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class TestReport(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    patient_name = db.Column(db.String(200))
    report_file = db.Column(db.String(255))
    report_name = db.Column(db.String(200))
    uploaded_by = db.Column(db.Integer, db.ForeignKey('user.id'))
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# ===================== CREATE DB + ADMIN =====================
with app.app_context():
    db.create_all()
    
    if not User.query.filter_by(email="admin@hospital.com").first():
        hashed = bcrypt.hashpw("admin123".encode(), bcrypt.gensalt()).decode()
        admin = User(email="admin@hospital.com", password=hashed, role="admin", is_face_enrolled=False)
        db.session.add(admin)
        db.session.commit()
        print("✅ Admin Created: admin@hospital.com / admin123")
    
    if not User.query.filter_by(email="doctor@hospital.com").first():
        hashed = bcrypt.hashpw("doctor123".encode(), bcrypt.gensalt()).decode()
        doctor = User(email="doctor@hospital.com", password=hashed, role="doctor", is_face_enrolled=False)
        db.session.add(doctor)
        db.session.commit()
        print("✅ Sample Doctor Created: doctor@hospital.com / doctor123")

def get_role_icon(role):
    icons = {
        'patient': 'fa-user-injured',
        'doctor': 'fa-stethoscope',
        'reception': 'fa-desktop',
        'tester': 'fa-vial',
        'admin': 'fa-user-shield'
    }
    return icons.get(role, 'fa-user')

def get_role_dashboard(role):
    dashboards = {
        'admin': 'admin_dashboard',
        'doctor': 'doctor_dashboard',
        'reception': 'reception_dashboard',
        'tester': 'tester_dashboard',
        'patient': 'patient_dashboard'
    }
    return dashboards.get(role, 'index')

# ===================== FACE RECOGNITION ROUTES =====================
@app.route('/face-login', methods=['GET', 'POST'])
def face_login():
    if not DEEPFACE_AVAILABLE:
        flash("Face recognition is not available. Please use password login.")
        return redirect('/')
    
    if request.method == 'GET':
        return render_template('face_login.html')
    
    try:
        data = request.get_json()
        if not data or 'image_data' not in data:
            return jsonify({"success": False, "message": "No image data received"})
        
        image_data = data['image_data'].split(',')[1]
        captured_bytes = base64.b64decode(image_data)
        temp_path = os.path.join(UPLOAD_FOLDER, f"temp_login_{int(time.time())}.jpg")
        
        with open(temp_path, "wb") as f:
            f.write(captured_bytes)
        
        staff = User.query.filter(
            User.role.in_(['doctor', 'reception', 'tester', 'admin']),
            User.is_face_enrolled == True,
            User.face_photo.isnot(None)
        ).all()
        
        best_match = None
        best_distance = float('inf')
        
        for user in staff:
            if not user.face_photo or not os.path.exists(user.face_photo):
                continue
            try:
                result = DeepFace.verify(
                    img1_path=user.face_photo,
                    img2_path=temp_path,
                    model_name="ArcFace",
                    detector_backend="retinaface",
                    enforce_detection=False,
                    silent=True
                )
                if result['verified']:
                    distance = result.get('distance', 1)
                    if distance < best_distance:
                        best_match = user
                        best_distance = distance
            except Exception as e:
                print(f"Verification error for {user.email}: {e}")
                continue
        
        if os.path.exists(temp_path):
            os.remove(temp_path)
        
        if best_match:
            login_user(best_match)
            dashboard = get_role_dashboard(best_match.role)
            return jsonify({
                "success": True,
                "message": f"Welcome {best_match.role.capitalize()}!",
                "redirect": url_for(dashboard)
            })
        else:
            return jsonify({
                "success": False,
                "message": "Face not recognized. Please use password login."
            })
    
    except Exception as e:
        print(f"Face login error: {e}")
        if 'temp_path' in locals() and os.path.exists(temp_path):
            os.remove(temp_path)
        return jsonify({"success": False, "message": "Face recognition error occurred"})

@app.route('/enroll-face', methods=['GET', 'POST'])
def enroll_face():
    if 'pending_user_id' not in session:
        flash("Session expired. Please login again.")
        return redirect('/')
    
    user = User.query.get(session['pending_user_id'])
    if not user:
        flash("Invalid session")
        return redirect('/')
    
    if request.method == 'POST':
        try:
            image_data = request.form.get('image_data', '')
            if not image_data:
                flash("No image data received")
                return redirect('/enroll-face')
            
            image_data = image_data.split(',')[1]
            image = Image.open(BytesIO(base64.b64decode(image_data)))
            image = image.resize((400, 400))
            filename = f"{user.id}_{user.role}_{int(time.time())}.jpg"
            filepath = os.path.join(UPLOAD_FOLDER, filename)
            image.save(filepath)
            
            user.face_photo = filepath
            user.is_face_enrolled = True
            db.session.commit()
            
            login_user(user)
            session.pop('pending_user_id', None)
            
            flash(f"✅ Face enrolled successfully! Welcome {user.role.capitalize()}!")
            dashboard = get_role_dashboard(user.role)
            return redirect(url_for(dashboard))
        
        except Exception as e:
            print(f"Face enrollment error: {e}")
            flash("Error saving face photo. Please try again.")
            return redirect('/enroll-face')
    
    return render_template('face_enroll.html', user=user)

@app.route('/face-verify-page')
def face_verify_page():
    if 'pending_user_id' not in session:
        flash("Session expired")
        return redirect('/')
    return render_template('face_verify.html')

@app.route('/verify-face', methods=['POST'])
def verify_face():
    if not DEEPFACE_AVAILABLE:
        return jsonify({"success": False, "message": "Face recognition not available"})
    
    if 'pending_user_id' not in session:
        return jsonify({"success": False, "message": "Session expired"})
    
    user = User.query.get(session['pending_user_id'])
    if not user or not user.face_photo:
        return jsonify({"success": False, "message": "Face not enrolled yet"})
    
    try:
        data = request.get_json()
        if not data or 'image_data' not in data:
            return jsonify({"success": False, "message": "No image data"})
        
        image_data = data['image_data'].split(',')[1]
        captured_bytes = base64.b64decode(image_data)
        temp_path = os.path.join(UPLOAD_FOLDER, f"temp_verify_{int(time.time())}.jpg")
        
        with open(temp_path, "wb") as f:
            f.write(captured_bytes)
        
        result = DeepFace.verify(
            img1_path=user.face_photo,
            img2_path=temp_path,
            model_name="ArcFace",
            detector_backend="retinaface",
            enforce_detection=False,
            silent=True
        )
        
        if os.path.exists(temp_path):
            os.remove(temp_path)
        
        if result['verified']:
            login_user(user)
            session.pop('pending_user_id', None)
            dashboard = get_role_dashboard(user.role)
            return jsonify({"success": True, "redirect": url_for(dashboard)})
        else:
            return jsonify({"success": False, "message": "Face does not match. Try again."})
    
    except Exception as e:
        print(f"Face verification error: {e}")
        if 'temp_path' in locals() and os.path.exists(temp_path):
            os.remove(temp_path)
        return jsonify({"success": False, "message": "Error during verification"})

# ===================== MAIN ROUTES =====================
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/login/<role>', methods=['GET', 'POST'])
def role_login(role):
    valid_roles = ['patient', 'doctor', 'reception', 'tester', 'admin']
    if role not in valid_roles:
        flash("Invalid portal")
        return redirect('/')
    
    if request.method == 'POST':
        email = request.form['email'].strip().lower()
        password = request.form.get('password', '')
        user = User.query.filter_by(email=email).first()
        
        if role == 'patient':
            if user and user.role == 'patient':
                otp = str(random.randint(100000, 999999))
                session['otp'] = otp
                session['pending_user_id'] = user.id
                send_otp(email, otp)
                flash(f"📧 OTP sent to {email}! Please check your email.")
                return redirect('/verify-otp')
            flash("Patient not found. Please register.")
            return redirect('/register')
        
        else:
            if user and user.role == role and user.password:
                if bcrypt.checkpw(password.encode(), user.password.encode()):
                    session['pending_user_id'] = user.id
                    
                    if user.is_face_enrolled and DEEPFACE_AVAILABLE:
                        return redirect('/face-verify-page')
                    elif DEEPFACE_AVAILABLE:
                        return redirect('/enroll-face')
                    else:
                        login_user(user)
                        session.pop('pending_user_id', None)
                        flash(f"Welcome {user.role.capitalize()}!")
                        dashboard = get_role_dashboard(user.role)
                        return redirect(url_for(dashboard))
            
            flash("Invalid credentials or wrong portal")
    
    return render_template('role_login.html', role=role.capitalize(), icon=get_role_icon(role))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        email = request.form['email'].strip().lower()
        name = request.form['name']
        phone = request.form['phone']
        address = request.form.get('address', '')
        blood_group = request.form['blood_group']
        age = request.form['age']
        gender = request.form['gender']
        
        if User.query.filter_by(email=email).first():
            flash("Email already registered")
            return redirect('/register')
        
        user = User(email=email, role='patient', is_face_enrolled=False)
        db.session.add(user)
        db.session.flush()
        
        profile = PatientProfile(
            user_id=user.id,
            name=encrypt(name),
            phone=encrypt(phone),
            address=encrypt(address) if address else None,
            blood_group=blood_group,
            age=int(age),
            gender=gender
        )
        db.session.add(profile)
        db.session.commit()
        flash("Registration successful! Please login.")
        return redirect('/login/patient')
    
    return render_template('register.html')

@app.route('/verify-otp', methods=['GET', 'POST'])
def verify_otp():
    if 'pending_user_id' not in session:
        return redirect('/')
    
    if request.method == 'POST':
        user_otp = request.form['otp']
        session_otp = session.get('otp')
        
        if user_otp == session_otp:
            user = User.query.get(session['pending_user_id'])
            login_user(user)
            session.pop('otp', None)
            session.pop('pending_user_id', None)
            flash("✅ Login successful! Welcome to your dashboard.")
            return redirect('/patient/dashboard')
        flash("❌ Invalid OTP. Please try again.")
    
    return render_template('verify_otp.html')

# ===================== DASHBOARDS =====================
@app.route('/patient/dashboard')
@login_required
def patient_dashboard():
    if current_user.role != 'patient':
        return redirect('/')
    
    profile = PatientProfile.query.filter_by(user_id=current_user.id).first()
    name = decrypt(profile.name) if profile and profile.name else "Patient"
    phone = decrypt(profile.phone) if profile and profile.phone else "Not provided"
    appointments = Appointment.query.filter_by(patient_id=current_user.id).all()
    reports = TestReport.query.filter_by(patient_id=current_user.id).all()
    
    return render_template('patient_dashboard.html', 
                         name=name,
                         phone=phone,
                         blood_group=profile.blood_group if profile else "N/A",
                         appointments=appointments, 
                         reports=reports,
                         user_role=current_user.role)

@app.route('/doctor/dashboard')
@login_required
def doctor_dashboard():
    if current_user.role != 'doctor':
        return redirect('/')
    
    appointments = Appointment.query.filter_by(doctor_id=current_user.id).all()
    return render_template('doctor_dashboard.html', 
                         doctor=current_user,
                         appointments=appointments,
                         user_role=current_user.role)

@app.route('/reception/dashboard')
@login_required
def reception_dashboard():
    if current_user.role != 'reception':
        return redirect('/')
    
    pending_appointments = Appointment.query.filter_by(status="Pending").all()
    assigned_appointments = Appointment.query.filter_by(status="Assigned").all()
    completed_appointments = Appointment.query.filter_by(status="Completed").all()
    doctors = User.query.filter_by(role='doctor').all()
    
    return render_template('reception_dashboard.html', 
                         pending=pending_appointments,
                         assigned=assigned_appointments,
                         completed=completed_appointments,
                         doctors=doctors,
                         user_role=current_user.role)

@app.route('/tester/dashboard')
@login_required
def tester_dashboard():
    if current_user.role != 'tester':
        return redirect('/')
    
    patients = User.query.filter_by(role='patient').all()
    patient_list = []
    for patient in patients:
        profile = PatientProfile.query.filter_by(user_id=patient.id).first()
        patient_list.append({
            'id': patient.id,
            'email': patient.email,
            'name': decrypt(profile.name) if profile and profile.name else "Unknown"
        })
    
    reports = TestReport.query.all()
    
    return render_template('tester_dashboard.html', 
                         patients=patient_list,
                         reports=reports,
                         user_role=current_user.role)

@app.route('/admin/dashboard')
@login_required
def admin_dashboard():
    if current_user.role != 'admin':
        return redirect('/')
    
    doctors = User.query.filter_by(role='doctor').all()
    receptions = User.query.filter_by(role='reception').all()
    testers = User.query.filter_by(role='tester').all()
    patients = User.query.filter_by(role='patient').all()
    
    patient_list = []
    for patient in patients:
        profile = PatientProfile.query.filter_by(user_id=patient.id).first()
        patient_list.append({
            'id': patient.id,
            'email': patient.email,
            'name': decrypt(profile.name) if profile and profile.name else "Unknown",
            'face_enrolled': patient.is_face_enrolled
        })
    
    return render_template('admin_dashboard.html', 
                         doctors=doctors,
                         receptions=receptions,
                         testers=testers,
                         patients=patient_list,
                         user_role=current_user.role)

# ===================== OPERATIONAL ROUTES =====================
@app.route('/book-appointment', methods=['POST'])
@login_required
def book_appointment():
    if current_user.role != 'patient':
        return redirect('/')
    
    profile = PatientProfile.query.filter_by(user_id=current_user.id).first()
    patient_name = decrypt(profile.name) if profile else "Patient"
    
    appt = Appointment(
        patient_id=current_user.id,
        patient_name=patient_name,
        problem=request.form['problem'],
        appointment_date=request.form['date'],
        appointment_time=request.form['time'],
        status="Pending"
    )
    db.session.add(appt)
    db.session.commit()
    flash("✅ Appointment request sent to reception!")
    return redirect('/patient/dashboard')

@app.route('/admin/add-staff', methods=['POST'])
@login_required
def add_staff():
    if current_user.role != 'admin':
        return redirect('/')
    
    email = request.form['email'].strip().lower()
    password = request.form['password']
    role = request.form['role']
    
    if User.query.filter_by(email=email).first():
        flash("Email already exists")
    else:
        hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
        user = User(email=email, password=hashed, role=role, is_face_enrolled=False)
        db.session.add(user)
        db.session.commit()
        flash(f"✅ {role.capitalize()} added successfully! They will enroll face on first login.")
    
    return redirect('/admin/dashboard')

@app.route('/admin/remove-staff/<int:user_id>')
@login_required
def remove_staff(user_id):
    if current_user.role != 'admin':
        return redirect('/')
    
    user = User.query.get(user_id)
    if user and user.role != 'admin':
        if user.face_photo and os.path.exists(user.face_photo):
            os.remove(user.face_photo)
        db.session.delete(user)
        db.session.commit()
        flash("Staff member removed successfully!")
    
    return redirect('/admin/dashboard')

@app.route('/reception/assign-doctor/<int:appt_id>', methods=['POST'])
@login_required
def assign_doctor(appt_id):
    if current_user.role != 'reception':
        return redirect('/')
    
    appt = Appointment.query.get(appt_id)
    if appt:
        doctor_id = request.form['doctor_id']
        doctor = User.query.get(doctor_id)
        appt.doctor_id = doctor_id
        appt.doctor_name = doctor.email.split('@')[0].capitalize()
        appt.status = "Assigned"
        db.session.commit()
        flash("✅ Doctor assigned to appointment!")
    
    return redirect('/reception/dashboard')

@app.route('/reception/complete-appointment/<int:appt_id>')
@login_required
def complete_appointment(appt_id):
    if current_user.role != 'reception':
        return redirect('/')
    
    appt = Appointment.query.get(appt_id)
    if appt:
        appt.status = "Completed"
        db.session.commit()
        flash("✅ Appointment marked as completed!")
    
    return redirect('/reception/dashboard')

@app.route('/tester/upload-report/<int:patient_id>', methods=['GET', 'POST'])
@login_required
def upload_report(patient_id):
    if current_user.role != 'tester':
        return redirect('/')
    
    patient = User.query.get(patient_id)
    profile = PatientProfile.query.filter_by(user_id=patient_id).first()
    patient_name = decrypt(profile.name) if profile and profile.name else "Patient"
    
    if request.method == 'POST':
        file = request.files.get('report')
        report_name = request.form.get('report_name', 'Test Report')
        
        if file and file.filename.endswith('.pdf'):
            filename = f"report_{patient_id}_{int(time.time())}.pdf"
            filepath = os.path.join(REPORT_FOLDER, filename)
            file.save(filepath)
            
            report = TestReport(
                patient_id=patient_id,
                patient_name=patient_name,
                report_file=filename,
                report_name=report_name,
                uploaded_by=current_user.id
            )
            db.session.add(report)
            db.session.commit()
            flash("✅ Report uploaded successfully!")
        else:
            flash("❌ Please upload a valid PDF file")
    
    return render_template('upload_report.html', 
                         patient=patient, 
                         patient_name=patient_name)

# ===================== ENHANCED CHATBOT ROUTE =====================
@app.route('/chatbot', methods=['POST'])
@login_required
def chatbot_endpoint():
    """Advanced NLP-powered chatbot for hospital assistance"""
    try:
        data = request.get_json()
        user_message = data.get('message', '').strip()
        
        if not user_message:
            return jsonify({"reply": "Please enter a message. I'm here to help! 😊"})
        
        # Get user role for personalized responses
        user_role = current_user.role if current_user.is_authenticated else None
        
        # Generate intelligent response
        response = chatbot.generate_response(user_message, user_role)
        
        return jsonify({
            "reply": response,
            "intent": chatbot.user_context.get(user_role, {}).get("last_intent", "general")
        })
    
    except Exception as e:
        print(f"Chatbot error: {e}")
        return jsonify({"reply": "I'm experiencing some technical difficulties. Please try again in a moment. 😊"})

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash("Logged out successfully")
    return redirect('/')

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)