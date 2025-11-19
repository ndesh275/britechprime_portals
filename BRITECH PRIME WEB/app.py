from flask import Flask, render_template, request, jsonify, session, redirect, url_for, send_from_directory
from flask_mail import Mail, Message
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import sqlite3
import random
import os
from datetime import datetime, timedelta
from functools import wraps
import requests
import base64
# from datetime import datetime

app = Flask(__name__)
app.secret_key = 'your-secret-key-here-change-in-production'

# File upload configuration
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'pdf', 'doc', 'docx', 'txt', 'png', 'jpg', 'jpeg', 'gif'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Email Configuration
# Email Configuration
# Email Configuration
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'connect.britechprime@gmail.com'
app.config['MAIL_PASSWORD'] = 'lyoo bfmn flku wihn'  # ✅ NEW APP PASSWORD
app.config['MAIL_DEFAULT_SENDER'] = ('BriTech Prime Verify', 'connect.britechprime@gmail.com')  # ✅ DISPLAY NAME

mail = Mail(app)

# Ensure upload directory exists
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(os.path.join(UPLOAD_FOLDER, 'documents'), exist_ok=True)
os.makedirs(os.path.join(UPLOAD_FOLDER, 'profiles'), exist_ok=True)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# ==================== DATABASE INITIALIZATION ====================
def init_db():
    conn = sqlite3.connect('britech.db')
    c = conn.cursor()
    
    # Users table - UPDATED WITH NEW FIELDS
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        client_id TEXT UNIQUE NOT NULL,
        full_name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        phone TEXT NOT NULL,
        id_number TEXT NOT NULL,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        service_code TEXT NOT NULL,
        account_type TEXT NOT NULL,
        business_name TEXT,
        business_type TEXT,
        business_address TEXT,
        business_reg_number TEXT,
        website TEXT,
        sole_owner INTEGER,
        date_of_birth TEXT,
        gender TEXT,
        address TEXT,
        occupation TEXT,
        status TEXT DEFAULT 'active',
        verified INTEGER DEFAULT 0,
        profile_picture TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        email_verified INTEGER DEFAULT 0,
        phone_verified INTEGER DEFAULT 0,
        last_login TIMESTAMP,
        password_changed_at TIMESTAMP
    )''')
    
    # Rest of the init_db() code remains the same...
    
    # Verification codes table
    c.execute('''CREATE TABLE IF NOT EXISTS verification_codes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        email TEXT NOT NULL,
        code TEXT NOT NULL,
        expiry_time TIMESTAMP NOT NULL,
        verified INTEGER DEFAULT 0,
        purpose TEXT DEFAULT 'signup',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    
    # Counter table for client IDs
    c.execute('''CREATE TABLE IF NOT EXISTS counters (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        service_code TEXT NOT NULL,
        year INTEGER NOT NULL,
        counter INTEGER DEFAULT 1000,
        UNIQUE(service_code, year)
    )''')
    
    # Projects table
    c.execute('''CREATE TABLE IF NOT EXISTS projects (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        project_id TEXT UNIQUE NOT NULL,
        client_id TEXT NOT NULL,
        service_code TEXT NOT NULL,
        project_type TEXT NOT NULL,
        title TEXT NOT NULL,
        description TEXT,
        amount_range TEXT NOT NULL,
        status TEXT DEFAULT 'pending',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (client_id) REFERENCES users(client_id)
    )''')
    
    # Messages table
    c.execute('''CREATE TABLE IF NOT EXISTS messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        sender_id TEXT NOT NULL,
        sender_type TEXT NOT NULL,
        recipient_id TEXT NOT NULL,
        recipient_type TEXT NOT NULL,
        subject TEXT NOT NULL,
        message TEXT NOT NULL,
        read INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    
    # Documents table
    # Documents table (UPDATED - includes document_type)
    c.execute('''CREATE TABLE IF NOT EXISTS documents (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        client_id TEXT NOT NULL,
        project_id TEXT,
        filename TEXT NOT NULL,
        original_filename TEXT NOT NULL,
        file_path TEXT NOT NULL,
        file_type TEXT NOT NULL,
        document_type TEXT DEFAULT 'other',
        uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (client_id) REFERENCES users(client_id),
        FOREIGN KEY (project_id) REFERENCES projects(project_id)
    )''')
    
    # Invoices table
    c.execute('''CREATE TABLE IF NOT EXISTS invoices (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        invoice_number TEXT UNIQUE NOT NULL,
        client_id TEXT NOT NULL,
        client_name TEXT NOT NULL,
        client_email TEXT NOT NULL,
        service_type TEXT NOT NULL,
        amount REAL NOT NULL,
        currency TEXT NOT NULL,
        status TEXT DEFAULT 'pending',
        due_date TEXT,
        payment_method TEXT,
        transaction_id TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        paid_at TIMESTAMP,
        FOREIGN KEY (client_id) REFERENCES users(client_id)
    )''')
    
    # Receipts table
    c.execute('''CREATE TABLE IF NOT EXISTS receipts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        receipt_number TEXT UNIQUE NOT NULL,
        invoice_number TEXT NOT NULL,
        client_id TEXT NOT NULL,
        amount REAL NOT NULL,
        currency TEXT NOT NULL,
        payment_method TEXT NOT NULL,
        transaction_id TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (client_id) REFERENCES users(client_id),
        FOREIGN KEY (invoice_number) REFERENCES invoices(invoice_number)
    )''')

    
    
    conn.commit()
    conn.close()

    
    
def init_settings_table():
    """Create settings table if not exists"""
    conn = sqlite3.connect('britech.db')
    c = conn.cursor()
    
    c.execute('''CREATE TABLE IF NOT EXISTS settings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        setting_key TEXT UNIQUE NOT NULL,
        setting_value TEXT,
        category TEXT NOT NULL,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    
    # Insert default settings
    default_settings = [
        # Company Information
        ('company_name', 'BriTech Prime', 'company'),
        ('company_email', 'connect.britechprime@gmail.com', 'company'),
        ('company_phone', '+254700000000', 'company'),
        ('company_address', 'Nairobi, Kenya', 'company'),
        ('company_website', 'https://britechprime.com', 'company'),
        
        # Email Settings
        ('smtp_server', 'smtp.gmail.com', 'email'),
        ('smtp_port', '587', 'email'),
        ('smtp_username', 'connect.britechprime@gmail.com', 'email'),
        ('smtp_use_tls', 'true', 'email'),
        ('smtp_from_name', 'BriTech Prime', 'email'),
        
        # SMS Settings
        ('twilio_account_sid', 'AC650134ffd941bea65d33dd63d6855474', 'sms'),
        ('twilio_phone', '+19403083281', 'sms'),
        ('sms_enabled', 'true', 'sms'),
        
        # Payment Settings
        ('intasend_enabled', 'true', 'payment'),
        ('intasend_public_key', 'ISPubKey_live_701b526c-5727-49e6-9b9e-da6f58c648e7', 'payment'),
        ('mpesa_enabled', 'false', 'payment'),
        ('paypal_enabled', 'false', 'payment'),
        
        # Invoice Settings
        ('invoice_prefix', 'INV', 'invoice'),
        ('receipt_prefix', 'RCP', 'invoice'),
        ('default_currency', 'KES', 'invoice'),
        ('payment_terms_days', '30', 'invoice'),
        ('invoice_terms', 'Payment due within 30 days. Late payments may incur additional charges.', 'invoice'),
        ('invoice_footer', 'Thank you for your business!', 'invoice'),
        ('auto_send_invoice', 'true', 'invoice'),
        ('auto_send_receipt', 'true', 'invoice'),
        
        # Security Settings
        ('session_timeout', '3600', 'security'),
        ('max_login_attempts', '5', 'security'),
        ('password_min_length', '8', 'security'),
        ('require_email_verification', 'true', 'security'),
        ('require_sms_verification', 'false', 'security'),
        ('enable_two_factor', 'false', 'security'),
        
        # System Settings
        ('maintenance_mode', 'false', 'system'),
        ('registration_enabled', 'true', 'system'),
        ('auto_backup_enabled', 'false', 'system'),
        ('app_name', 'BriTech Prime Portal', 'system'),
        ('support_email', 'connect.britechprime@gmail.com', 'system'),
        ('timezone', 'Africa/Nairobi', 'system'),
    ]
    
    for key, value, category in default_settings:
        c.execute('''INSERT OR IGNORE INTO settings (setting_key, setting_value, category)
                     VALUES (?, ?, ?)''', (key, value, category))
    
    conn.commit()
    conn.close()
    print("✅ Settings table initialized with default values")

# ==================== UTILITY FUNCTIONS ====================
def generate_client_id(service_code):
    """Generate unique client ID with proper sequential numbering"""
    conn = sqlite3.connect('britech.db')
    c = conn.cursor()
    year = datetime.now().year
    
    # Check if counter exists for this service and year
    c.execute('SELECT counter FROM counters WHERE service_code = ? AND year = ?', (service_code, year))
    result = c.fetchone()
    
    if result:
        # ✅ INCREMENT from existing counter
        counter = result[0] + 1
        c.execute('UPDATE counters SET counter = ? WHERE service_code = ? AND year = ?', 
                  (counter, service_code, year))
    else:
        # ✅ FIRST CLIENT: Start at 1001 (not 1001 initial value)
        counter = 1001
        c.execute('INSERT INTO counters (service_code, year, counter) VALUES (?, ?, ?)', 
                  (service_code, year, counter))
    
    conn.commit()
    conn.close()
    
    # Format: BTP-WD-1001-2025
    return f"BTP-{service_code}-{counter}-{year}"

def fix_duplicate_client_ids():
    """
    ONE-TIME FIX: Clean up duplicate IDs and reassign proper sequential IDs
    ⚠️ RUN THIS ONCE, then delete this function
    """
    conn = sqlite3.connect('britech.db')
    c = conn.cursor()
    year = datetime.now().year
    
    # Get all non-admin users ordered by creation
    c.execute('''SELECT id, client_id, service_code, created_at 
                 FROM users 
                 WHERE username != "CEO" 
                 ORDER BY created_at ASC''')
    users = c.fetchall()
    
    # Track counters per service
    service_counters = {}
    
    for user in users:
        user_id, old_client_id, service_code, created_at = user
        
        # Initialize counter for this service if not exists
        if service_code not in service_counters:
            service_counters[service_code] = 1001
        else:
            service_counters[service_code] += 1
        
        # Generate new proper ID
        new_client_id = f"BTP-{service_code}-{service_counters[service_code]}-{year}"
        
        # Update user
        c.execute('UPDATE users SET client_id = ? WHERE id = ?', (new_client_id, user_id))
        
        # Update counter in database
        c.execute('''INSERT OR REPLACE INTO counters (service_code, year, counter) 
                     VALUES (?, ?, ?)''', (service_code, year, service_counters[service_code]))
        
        print(f"✅ Fixed: {old_client_id} → {new_client_id}")
    
    conn.commit()
    conn.close()
    print("✅ All client IDs fixed!")


def generate_verification_code():
    return str(random.randint(100000, 999999))



def create_admin_user():
    """Create admin user with ID BTP-ADMIN-0001-2025"""
    conn = sqlite3.connect('britech.db')
    c = conn.cursor()
    
    # Check if admin exists
    c.execute('SELECT id FROM users WHERE username = ?', ('CEO',))
    if c.fetchone():
        conn.close()
        return
    
    year = datetime.now().year
    
    # ✅ Set ADMIN counter to 1 (so admin gets 0001)
    c.execute('INSERT OR IGNORE INTO counters (service_code, year, counter) VALUES (?, ?, ?)', 
              ('ADMIN', year, 1))
    
    # ✅ Create admin with ID 001
    admin_password = generate_password_hash('AdminBP')
    c.execute('''INSERT INTO users 
        (client_id, full_name, email, phone, id_number, username, password, 
        service_code, account_type, status, verified)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
        (f'BTP-ADMIN-001-{year}', 'Admin CEO', 'connect.britechprime@gmail.com', 
         '+254700000000', 'ADMIN0001', 'CEO', admin_password, 
         'ADMIN', 'business', 'active', 1))
    
    conn.commit()
    conn.close()
    print(f"✅ Admin user created: BTP-ADMIN-0001-{year}")


    


# ==================== SMS CONFIGURATION (ADD THIS RIGHT AFTER EMAIL CONFIG) ====================
from twilio.rest import Client

# SMS Configuration (Twilio)
TWILIO_ACCOUNT_SID = 'AC650134ffd941bea65d33dd63d6855474'
TWILIO_AUTH_TOKEN = '21ea6beef66e2acd5bafa4ac5102d619'
TWILIO_PHONE_NUMBER = '+19403083281'

try:
    twilio_client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
    print("✅ Twilio client initialized successfully")
except Exception as e:
    print(f"❌ Twilio initialization error: {e}")
    twilio_client = None

def send_verification_sms(phone, name, code, purpose='signup'):
    """Send verification code via SMS using Twilio"""
    try:
        if not twilio_client:
            print("❌ Twilio client not initialized")
            return False
        
        # Format phone number (ensure it has country code)
        formatted_phone = phone.strip()
        
        # Handle Kenyan numbers
        if formatted_phone.startswith('0'):
            formatted_phone = '+254' + formatted_phone[1:]
        elif formatted_phone.startswith('254'):
            formatted_phone = '+' + formatted_phone
        elif formatted_phone.startswith('7') or formatted_phone.startswith('1'):
            formatted_phone = '+254' + formatted_phone
        elif not formatted_phone.startswith('+'):
            formatted_phone = '+254' + formatted_phone
        
        print(f"📱 Sending SMS to: {formatted_phone}")
        
        purpose_text = 'Account Verification' if purpose == 'signup' else 'Login Verification'
        
        message_body = f"""BriTech Prime - {purpose_text}

Hi {name},

Your verification code is: {code}

This code will expire in 10 minutes.

If you didn't request this, please ignore this message.

- BriTech Prime Team"""
        
        message = twilio_client.messages.create(
            body=message_body,
            from_=TWILIO_PHONE_NUMBER,
            to=formatted_phone
        )
        
        print(f"✅ SMS sent successfully! SID: {message.sid}")
        return True
        
    except Exception as e:
        print(f"❌ SMS error: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


# ==================== EMAIL FUNCTIONS ====================
def send_verification_email(email, name, code, purpose='signup'):
    try:
        msg = Message(
            'Verify Your BriTech Prime Account' if purpose == 'signup' else 'BriTech Prime Verification Code',
            recipients=[email]
        )
        msg.html = f"""
        <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
            <h2 style="color: #667eea;">BriTech Prime</h2>
            <p>Hi {name},</p>
            <p>Your verification code is:</p>
            <div style="background: #f7fafc; padding: 20px; text-align: center; margin: 20px 0;">
                <h1 style="color: #667eea; font-size: 32px; letter-spacing: 5px;">{code}</h1>
            </div>
            <p>This code will expire in 10 minutes.</p>
            <p>If you didn't request this, please ignore this email.</p>
            <hr style="margin: 30px 0; border: none; border-top: 1px solid #e2e8f0;">
            <p style="color: #718096; font-size: 12px;">BriTech Prime - Innovating Your Digital Future</p>
        </div>
        """
        mail.send(msg)
        return True
    except Exception as e:
        print(f"Email error: {e}")
        return False

def send_account_action_email(email, name, action, reason=''):
    try:
        msg = Message(
            f'BriTech Prime Account {action.capitalize()}',
            recipients=[email]
        )
        msg.html = f"""
        <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
            <h2 style="color: #667eea;">BriTech Prime</h2>
            <p>Dear {name},</p>
            <p>Your account has been <strong>{action}</strong>.</p>
            {f'<p><strong>Reason:</strong> {reason}</p>' if reason else ''}
            <p>If you have any questions, please contact our support team.</p>
            <hr style="margin: 30px 0; border: none; border-top: 1px solid #e2e8f0;">
            <p style="color: #718096; font-size: 12px;">BriTech Prime - Innovating Your Digital Future</p>
        </div>
        """
        mail.send(msg)
        return True
    except Exception as e:
        print(f"Email error: {e}")
        return False

def send_invoice_email(email, name, invoice_number, amount, currency):
    try:
        msg = Message(
            f'New Invoice from BriTech Prime - {invoice_number}',
            recipients=[email]
        )
        msg.html = f"""
        <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
            <h2 style="color: #667eea;">BriTech Prime - New Invoice</h2>
            <p>Dear {name},</p>
            <p>You have received a new invoice from BriTech Prime.</p>
            <div style="background: #f7fafc; padding: 20px; border-radius: 8px; margin: 20px 0;">
                <p><strong>Invoice Number:</strong> {invoice_number}</p>
                <p><strong>Amount:</strong> {currency} {amount:,.2f}</p>
                <p><strong>Status:</strong> Pending Payment</p>
            </div>
            <p>Please log in to your client portal to view and pay this invoice.</p>
            <hr style="margin: 30px 0; border: none; border-top: 1px solid #e2e8f0;">
            <p style="color: #718096; font-size: 12px;">BriTech Prime - Innovating Your Digital Future</p>
        </div>
        """
        mail.send(msg)
        return True
    except Exception as e:
        print(f"Email error: {e}")
        return False

def send_payment_confirmation_email(email, name, receipt_number, amount, currency, method):
    try:
        msg = Message(
            f'Payment Confirmation - {receipt_number}',
            recipients=[email]
        )
        msg.html = f"""
        <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
            <h2 style="color: #48bb78;">Payment Successful!</h2>
            <p>Dear {name},</p>
            <p>Thank you for your payment. Your transaction has been completed successfully.</p>
            <div style="background: #f7fafc; padding: 20px; border-radius: 8px; margin: 20px 0;">
                <p><strong>Receipt Number:</strong> {receipt_number}</p>
                <p><strong>Amount Paid:</strong> {currency} {amount:,.2f}</p>
                <p><strong>Payment Method:</strong> {method}</p>
                <p><strong>Date:</strong> {datetime.now().strftime('%B %d, %Y at %I:%M %p')}</p>
            </div>
            <p>You can download your receipt from the client portal.</p>
            <hr style="margin: 30px 0; border: none; border-top: 1px solid #e2e8f0;">
            <p style="color: #718096; font-size: 12px;">BriTech Prime - Innovating Your Digital Future</p>
        </div>
        """
        mail.send(msg)
        return True
    except Exception as e:
        print(f"Email error: {e}")
        return False

def send_admin_payment_notification(client_name, receipt_number, amount, currency):
    try:
        msg = Message(
            f'Payment Received - {receipt_number}',
            recipients=['connect.britechprime@gmail.com']
        )
        msg.html = f"""
        <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
            <h2 style="color: #48bb78;">New Payment Received</h2>
            <p>A new payment has been received.</p>
            <div style="background: #f7fafc; padding: 20px; border-radius: 8px; margin: 20px 0;">
                <p><strong>Client:</strong> {client_name}</p>
                <p><strong>Receipt Number:</strong> {receipt_number}</p>
                <p><strong>Amount:</strong> {currency} {amount:,.2f}</p>
                <p><strong>Date:</strong> {datetime.now().strftime('%B %d, %Y at %I:%M %p')}</p>
            </div>
            <p style="color: #718096; font-size: 12px;">BriTech Prime Admin Notification</p>
        </div>
        """
        mail.send(msg)
        return True
    except Exception as e:
        print(f"Email error: {e}")
        return False
    
# ==================== DECORATORS ====================
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_type' not in session or session['user_type'] != 'admin':
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# ==================== BASIC ROUTES ====================
@app.route('/')
def index():
    return redirect(url_for('login'))

@app.route('/static/<path:path>')
def send_static(path):
    return send_from_directory('static', path)

@app.route('/uploads/<path:path>')
def send_upload(path):
    return send_from_directory('uploads', path)

@app.route('/login')
def login():
    return render_template('login.html')

@app.route('/admin-portal')
@admin_required
def admin_portal():
    return render_template('admin_portal.html')

@app.route('/client-portal')
@login_required
def client_portal():
    return render_template('client_portal.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# ==================== AUTHENTICATION ROUTES ====================
@app.route('/api/login', methods=['POST'])
def api_login():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    verification_method = data.get('verification_method', 'email')
    show_verification = data.get('show_verification', False)
    
    print(f"🔐 Login attempt - Username: {username}, Method: {verification_method}, Show Verification: {show_verification}")
    
    # Check for admin login
    if username == 'CEO' and password == 'AdminBP':
        session['user_type'] = 'admin'
        session['username'] = 'CEO'
        return jsonify({'success': True, 'redirect': '/admin-portal', 'type': 'admin'})
    
    # Check for regular user
    conn = sqlite3.connect('britech.db')
    c = conn.cursor()
    c.execute('SELECT * FROM users WHERE username = ?', (username,))
    user = c.fetchone()
    conn.close()
    
    if not user:
        return jsonify({'success': False, 'message': 'Username not found'})
    
    if not check_password_hash(user[7], password):
        return jsonify({'success': False, 'message': 'Incorrect password'})
    
    if user[20] == 'disabled':
        return jsonify({'success': False, 'message': 'Your account has been disabled. Contact support.'})
    
    # If just checking credentials (not ready to send verification yet)
    if not show_verification:
        return jsonify({
            'success': True,
            'credentials_valid': True,
            'email': user[3],
            'phone': user[4],
            'name': user[2]
        })
    
    # Generate and send verification code
    code = generate_verification_code()
    expiry = datetime.now() + timedelta(minutes=10)
    
    conn = sqlite3.connect('britech.db')
    c = conn.cursor()
    c.execute('INSERT INTO verification_codes (email, code, expiry_time, purpose) VALUES (?, ?, ?, ?)', 
              (user[3], code, expiry, 'login'))
    conn.commit()
    conn.close()
    
    # Send verification based on selected method
    sent = False
    contact_info = ''
    method_label = ''
    
    if verification_method == 'sms':
        print(f"📱 Sending SMS verification to: {user[4]}")
        sent = send_verification_sms(user[4], user[2], code, 'login')
        contact_info = user[4]
        method_label = 'SMS'
    else:
        print(f"📧 Sending Email verification to: {user[3]}")
        sent = send_verification_email(user[3], user[2], code, 'login')
        contact_info = user[3]
        method_label = 'Email'
    
    print(f"{'✅' if sent else '❌'} Verification {method_label} sent: {sent}")
    
    return jsonify({
        'success': True, 
        'needs_verification': True,
        'email': user[3],
        'phone': user[4],
        'name': user[2],
        'verification_method': verification_method,
        'contact_info': contact_info,
        'method_label': method_label,
        'code_for_testing': code if not sent else None,
        'sent_successfully': sent
    })


@app.route('/api/signup', methods=['POST'])
def api_signup():
    data = request.get_json()
    
    # Generate client ID
    client_id = generate_client_id(data['serviceCode'])
    
    # Hash password
    hashed_password = generate_password_hash(data['password'])
    
    conn = sqlite3.connect('britech.db')
    c = conn.cursor()
    
    try:
        if data['accountType'] == 'business':
            c.execute('''INSERT INTO users 
                (client_id, full_name, email, phone, id_number, username, password, 
                service_code, account_type, business_name, business_type, business_address, 
                business_reg_number, website, sole_owner)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                (client_id, data['fullName'], data['email'], data['phone'], data['idNumber'],
                 data['username'], hashed_password, data['serviceCode'], data['accountType'],
                 data.get('businessName'), data.get('businessType'), data.get('businessAddress'),
                 data.get('businessRegNumber'), data.get('website'), data.get('soleOwner', 0)))
        else:
            c.execute('''INSERT INTO users 
                (client_id, full_name, email, phone, id_number, username, password, 
                service_code, account_type, date_of_birth, gender, address, occupation)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                (client_id, data['fullName'], data['email'], data['phone'], data['idNumber'],
                 data['username'], hashed_password, data['serviceCode'], data['accountType'],
                 data.get('dateOfBirth'), data.get('gender'), data.get('address'), 
                 data.get('occupation')))
        
        conn.commit()
        
        # Generate verification code
        code = generate_verification_code()
        expiry = datetime.now() + timedelta(minutes=10)
        
        c.execute('INSERT INTO verification_codes (email, code, expiry_time) VALUES (?, ?, ?)', 
                  (data['email'], code, expiry))
        conn.commit()
        conn.close()
        
        # Send email
        email_sent = send_verification_email(data['email'], data['fullName'], code)
        
        return jsonify({
            'success': True,
            'client_id': client_id,
            'needs_verification': True,
            'email': data['email'],
            'name': data['fullName'],
            'code_for_testing': code if not email_sent else None
        })
        
    except sqlite3.IntegrityError as e:
        conn.close()
        if 'username' in str(e):
            return jsonify({'success': False, 'message': 'Username already exists'})
        elif 'email' in str(e):
            return jsonify({'success': False, 'message': 'Email already exists'})
        else:
            return jsonify({'success': False, 'message': 'User already exists'})

@app.route('/api/verify-email', methods=['POST'])
def api_verify():
    data = request.get_json()
    email = data.get('email')
    code = data.get('code')
    
    conn = sqlite3.connect('britech.db')
    c = conn.cursor()
    c.execute('''SELECT * FROM verification_codes 
                 WHERE email = ? AND code = ? AND verified = 0 
                 ORDER BY created_at DESC LIMIT 1''', (email, code))
    verification = c.fetchone()
    
    if not verification:
        conn.close()
        return jsonify({'success': False, 'message': 'Invalid verification code'})
    
    # Check expiry
    expiry = datetime.strptime(verification[3], '%Y-%m-%d %H:%M:%S.%f')
    if datetime.now() > expiry:
        conn.close()
        return jsonify({'success': False, 'message': 'Verification code expired'})
    
    # Mark as verified
    c.execute('UPDATE verification_codes SET verified = 1 WHERE id = ?', (verification[0],))
    c.execute('UPDATE users SET verified = 1, status = ?, email_verified = 1, last_login = ? WHERE email = ?', 
              ('active', datetime.now(), email))  # ← ADD THIS LINE
    
    # Get user data
    c.execute('SELECT id, client_id, username FROM users WHERE email = ?', (email,))
    user = c.fetchone()
    
    conn.commit()
    conn.close()
    
    if not user:
        return jsonify({'success': False, 'message': 'User not found'})
    
    # Set session
    session['user_id'] = user[0]
    session['client_id'] = user[1]
    session['username'] = user[2]
    session['user_type'] = 'client'
    
    return jsonify({'success': True, 'redirect': '/client-portal'})

@app.route('/api/check-username', methods=['POST'])
def check_username():
    data = request.get_json()
    username = data.get('username')
    
    conn = sqlite3.connect('britech.db')
    c = conn.cursor()
    c.execute('SELECT id FROM users WHERE username = ?', (username,))
    exists = c.fetchone() is not None
    conn.close()
    
    return jsonify({'exists': exists})

@app.route('/api/check-user-info', methods=['POST'])
def check_user_info():
    """Get user contact info for verification method selection"""
    data = request.get_json()
    username = data.get('username')
    
    if not username:
        return jsonify({'success': False})
    
    conn = sqlite3.connect('britech.db')
    c = conn.cursor()
    c.execute('SELECT email, phone FROM users WHERE username = ?', (username,))
    user = c.fetchone()
    conn.close()
    
    if user:
        return jsonify({
            'success': True,
            'email': user[0],
            'phone': user[1]
        })
    
    return jsonify({'success': False})


# ==================== ADMIN ROUTES (FIXED) ====================
@app.route('/api/admin/stats')
@admin_required
def admin_stats():
    try:
        conn = sqlite3.connect('britech.db')
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        
        # Total clients
        c.execute('SELECT COUNT(*) as count FROM users WHERE username != "CEO"')
        total_clients = c.fetchone()['count']
        
        # Active clients
        c.execute('SELECT COUNT(*) as count FROM users WHERE status = "active" AND username != "CEO"')
        active_clients = c.fetchone()['count']
        
        # Active projects
        c.execute('SELECT COUNT(*) as count FROM projects WHERE status = "active" OR status = "pending"')
        active_projects = c.fetchone()['count']
        
        # Unread messages
        c.execute('SELECT COUNT(*) as count FROM messages WHERE read = 0 AND recipient_type = "admin"')
        unread_messages = c.fetchone()['count']
        
        # Pending invoices
        c.execute("SELECT COUNT(*) as count FROM invoices WHERE status = 'pending'")
        pending_invoices = c.fetchone()['count']
        
        # Total revenue
        c.execute("SELECT COALESCE(SUM(amount), 0) as total FROM invoices WHERE status = 'paid'")
        total_revenue = c.fetchone()['total']
        
        # Monthly revenue
        current_month = datetime.now().strftime('%Y-%m')
        c.execute("SELECT COALESCE(SUM(amount), 0) as total FROM invoices WHERE status = 'paid' AND strftime('%Y-%m', paid_at) = ?", (current_month,))
        monthly_revenue = c.fetchone()['total']
        
        conn.close()
        
        return jsonify({
            'success': True,  # ✅ FIXED
            'total_clients': total_clients,
            'active_clients': active_clients,
            'active_projects': active_projects,
            'unread_messages': unread_messages,
            'pending_invoices': pending_invoices,
            'monthly_revenue': float(monthly_revenue),
            'total_revenue': float(total_revenue),
            'active_sessions': active_clients
        })
    except Exception as e:
        print(f"Error in admin_stats: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'message': str(e),
            'total_clients': 0,
            'active_clients': 0,
            'active_projects': 0,
            'unread_messages': 0,
            'pending_invoices': 0,
            'monthly_revenue': 0,
            'total_revenue': 0,
            'active_sessions': 0
        }), 500

# Add these routes to your app.py (after line 1000)

# ==================== SETTINGS ROUTES ====================

@app.route('/api/admin/settings/get', methods=['GET'])
@admin_required
def get_settings():
    """Get all system settings"""
    try:
        conn = sqlite3.connect('britech.db')
        c = conn.cursor()
        
        # Check if settings table exists
        c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='settings'")
        if not c.fetchone():
            # Create table if it doesn't exist
            init_settings_table()
        
        # Get all settings
        c.execute('SELECT setting_key, setting_value, category FROM settings')
        settings_rows = c.fetchall()
        
        settings = {}
        for row in settings_rows:
            key, value, category = row
            if category not in settings:
                settings[category] = {}
            settings[category][key] = value
        
        conn.close()
        
        # If no settings exist, initialize with defaults
        if not settings:
            init_settings_table()
            return get_settings()
        
        return jsonify({
            'success': True,
            'settings': settings
        })
        
    except Exception as e:
        print(f"Error loading settings: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500

@app.route('/api/admin/settings/update', methods=['POST'])
@admin_required
def update_settings():
    """Update system settings"""
    try:
        data = request.get_json()
        category = data.get('category')
        settings_data = data.get('settings', {})
        
        conn = sqlite3.connect('britech.db')
        c = conn.cursor()
        
        for key, value in settings_data.items():
            c.execute('''INSERT OR REPLACE INTO settings (setting_key, setting_value, category, updated_at)
                         VALUES (?, ?, ?, ?)''',
                      (key, value, category, datetime.now()))
        
        conn.commit()
        conn.close()
        
        return jsonify({
            'success': True,
            'message': 'Settings updated successfully'
        })
        
    except Exception as e:
        print(f"Error updating settings: {e}")
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500


@app.route('/api/admin/change-password', methods=['POST'])
@admin_required
def admin_change_password():
    """Change admin password"""
    try:
        data = request.get_json()
        current_password = data.get('current_password')
        new_password = data.get('new_password')
        
        conn = sqlite3.connect('britech.db')
        c = conn.cursor()
        
        # Get admin user
        c.execute('SELECT password FROM users WHERE username = ?', ('CEO',))
        admin = c.fetchone()
        
        if not admin:
            conn.close()
            return jsonify({
                'success': False,
                'message': 'Admin user not found'
            }), 404
        
        # Verify current password
        if not check_password_hash(admin[0], current_password):
            conn.close()
            return jsonify({
                'success': False,
                'message': 'Current password is incorrect'
            }), 400
        
        # Update password
        hashed_password = generate_password_hash(new_password)
        c.execute('UPDATE users SET password = ?, password_changed_at = ? WHERE username = ?',
                  (hashed_password, datetime.now(), 'CEO'))
        
        conn.commit()
        conn.close()
        
        return jsonify({
            'success': True,
            'message': 'Password changed successfully'
        })
        
    except Exception as e:
        print(f"Error changing password: {e}")
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500


@app.route('/api/admin/test-email', methods=['POST'])
@admin_required
def test_email_settings():
    """Test email configuration"""
    try:
        data = request.get_json()
        test_email = data.get('test_email', 'connect.britechprime@gmail.com')
        
        # Send test email
        msg = Message(
            'BriTech Prime - Email Test',
            recipients=[test_email]
        )
        msg.html = f"""
        <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
            <h2 style="color: #667eea;">BriTech Prime Email Test</h2>
            <p>This is a test email from your BriTech Prime Admin Portal.</p>
            <p>If you received this, your email configuration is working correctly!</p>
            <p style="color: #718096; font-size: 12px; margin-top: 30px;">
                Sent at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
            </p>
        </div>
        """
        mail.send(msg)
        
        return jsonify({
            'success': True,
            'message': f'Test email sent to {test_email}'
        })
        
    except Exception as e:
        print(f"Email test error: {e}")
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500


@app.route('/api/admin/test-sms', methods=['POST'])
@admin_required
def test_sms_settings():
    """Test SMS configuration"""
    try:
        data = request.get_json()
        test_phone = data.get('test_phone', '+254700000000')
        
        # Send test SMS
        success = send_verification_sms(test_phone, 'Admin', '123456', 'test')
        
        if success:
            return jsonify({
                'success': True,
                'message': f'Test SMS sent to {test_phone}'
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Failed to send SMS'
            }), 400
        
    except Exception as e:
        print(f"SMS test error: {e}")
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500


@app.route('/api/admin/backup-database', methods=['POST'])
@admin_required
def backup_database():
    """Create database backup"""
    try:
        import shutil
        from datetime import datetime
        
        # Create backups directory if not exists
        backup_dir = 'backups'
        os.makedirs(backup_dir, exist_ok=True)
        
        # Generate backup filename
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_file = f'britech_backup_{timestamp}.db'
        backup_path = os.path.join(backup_dir, backup_file)
        
        # Copy database
        shutil.copy2('britech.db', backup_path)
        
        return jsonify({
            'success': True,
            'message': 'Database backup created successfully',
            'filename': backup_file
        })
        
    except Exception as e:
        print(f"Backup error: {e}")
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500


# Initialize settings table
def init_settings_table():
    """Create settings table if not exists"""
    conn = sqlite3.connect('britech.db')
    c = conn.cursor()
    
    c.execute('''CREATE TABLE IF NOT EXISTS settings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        setting_key TEXT UNIQUE NOT NULL,
        setting_value TEXT,
        category TEXT NOT NULL,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    
    # Insert default settings
    default_settings = [
        # Company Information
        ('company_name', 'BriTech Prime', 'company'),
        ('company_email', 'connect.britechprime@gmail.com', 'company'),
        ('company_phone', '+254700000000', 'company'),
        ('company_address', 'Nairobi, Kenya', 'company'),
        ('company_website', 'https://britechprime.com', 'company'),
        
        # Email Settings
        ('smtp_server', 'smtp.gmail.com', 'email'),
        ('smtp_port', '587', 'email'),
        ('smtp_username', 'connect.britechprime@gmail.com', 'email'),
        ('smtp_use_tls', 'true', 'email'),
        
        # SMS Settings
        ('twilio_account_sid', 'AC650134ffd941bea65d33dd63d6855474', 'sms'),
        ('twilio_phone', '+19403083281', 'sms'),
        ('sms_enabled', 'true', 'sms'),
        
        # Payment Settings
        ('mpesa_enabled', 'false', 'payment'),
        ('intasend_enabled', 'true', 'payment'),
        ('intasend_public_key', 'ISPubKey_live_701b526c-5727-49e6-9b9e-da6f58c648e7', 'payment'),
        ('paypal_enabled', 'false', 'payment'),
        
        # Invoice Settings
        ('invoice_prefix', 'INV', 'invoice'),
        ('receipt_prefix', 'RCP', 'invoice'),
        ('default_currency', 'KES', 'invoice'),
        ('invoice_terms', 'Payment due within 30 days', 'invoice'),
        
        # Security Settings
        ('session_timeout', '3600', 'security'),
        ('max_login_attempts', '5', 'security'),
        ('password_min_length', '8', 'security'),
        ('require_email_verification', 'true', 'security'),
        
        # System Settings
        ('maintenance_mode', 'false', 'system'),
        ('registration_enabled', 'true', 'system'),
        ('auto_backup_enabled', 'false', 'system'),
    ]
    
    for key, value, category in default_settings:
        c.execute('''INSERT OR IGNORE INTO settings (setting_key, setting_value, category)
                     VALUES (?, ?, ?)''', (key, value, category))
    
    conn.commit()
    conn.close()

# Call this in your init_db() function
# Add this line at the end of init_db():
# init_settings_table()

@app.route('/api/admin/create-client', methods=['POST'])
@admin_required
def admin_create_client():
    """Admin creates a new client account (no verification needed)"""
    try:
        data = request.get_json()
        
        # Generate client ID
        client_id = generate_client_id(data['serviceCode'])
        
        # Hash password
        hashed_password = generate_password_hash(data['password'])
        
        conn = sqlite3.connect('britech.db')
        c = conn.cursor()
        
        try:
            if data['accountType'] == 'business':
                c.execute('''INSERT INTO users 
                    (client_id, full_name, email, phone, id_number, username, password, 
                    service_code, account_type, business_name, business_type, business_address, 
                    business_reg_number, website, status, verified, email_verified)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                    (client_id, data['fullName'], data['email'], data['phone'], data['idNumber'],
                     data['username'], hashed_password, data['serviceCode'], data['accountType'],
                     data.get('businessName'), data.get('businessType'), data.get('businessAddress'),
                     data.get('businessRegNumber'), data.get('website'), 'active', 1, 1))
            else:
                c.execute('''INSERT INTO users 
                    (client_id, full_name, email, phone, id_number, username, password, 
                    service_code, account_type, date_of_birth, gender, address, occupation,
                    status, verified, email_verified)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                    (client_id, data['fullName'], data['email'], data['phone'], data['idNumber'],
                     data['username'], hashed_password, data['serviceCode'], data['accountType'],
                     data.get('dateOfBirth'), data.get('gender'), data.get('address'), 
                     data.get('occupation'), 'active', 1, 1))
            
            conn.commit()
            conn.close()
            
            return jsonify({
                'success': True,
                'client_id': client_id,
                'message': 'Client created successfully'
            })
            
        except sqlite3.IntegrityError as e:
            conn.close()
            if 'username' in str(e):
                return jsonify({'success': False, 'message': 'Username already exists'}), 400
            elif 'email' in str(e):
                return jsonify({'success': False, 'message': 'Email already exists'}), 400
            else:
                return jsonify({'success': False, 'message': 'User already exists'}), 400
                
    except Exception as e:
        print(f"Error creating client: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500
    

@app.route('/api/admin/clients')
@admin_required
def admin_clients():
    try:
        conn = sqlite3.connect('britech.db')
        c = conn.cursor()
        c.execute('''SELECT client_id, full_name, email, phone, service_code, account_type, 
                     status, username, created_at FROM users 
                     WHERE username != "CEO" 
                     ORDER BY created_at DESC''')
        clients = c.fetchall()
        conn.close()
        
        return jsonify({
            'success': True,  # ✅ FIXED
            'clients': [{
                'client_id': c[0],
                'full_name': c[1],
                'email': c[2],
                'phone': c[3],
                'service_code': c[4],
                'account_type': c[5],
                'status': c[6],
                'username': c[7],
                'created_at': c[8]
            } for c in clients]
        })
    except Exception as e:
        print(f"Error loading clients: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'message': str(e),
            'clients': []
        }), 500


@app.route('/api/admin/client/<client_id>')
@admin_required
def admin_client_detail(client_id):
    conn = sqlite3.connect('britech.db')
    conn.row_factory = sqlite3.Row  # ✅ This makes columns accessible by name
    c = conn.cursor()
    
    c.execute('SELECT * FROM users WHERE client_id = ?', (client_id,))
    user_row = c.fetchone()
    
    if not user_row:
        conn.close()
        return jsonify({'success': False, 'message': 'Client not found'})
    
    # Convert Row object to dict for easier access
    user = dict(user_row)
    
    c.execute('SELECT * FROM projects WHERE client_id = ? ORDER BY created_at DESC', (client_id,))
    projects = c.fetchall()
    
    c.execute('SELECT * FROM documents WHERE client_id = ? ORDER BY uploaded_at DESC', (client_id,))
    documents = c.fetchall()
    
    c.execute('SELECT * FROM messages WHERE sender_id = ? OR recipient_id = ? ORDER BY created_at DESC', 
              (client_id, client_id))
    messages = c.fetchall()
    
    conn.close()
    
    return jsonify({
        'success': True,
        'client': {
            'client_id': user['client_id'],
            'full_name': user['full_name'],
            'email': user['email'],
            'phone': user['phone'],
            'username': user['username'],
            'service_code': user['service_code'],  # ✅ Now explicitly included
            'service': user['service_code'],        # ✅ Also send as 'service' for fallback
            'account_type': user['account_type'],
            'status': user['status'],
            'created_at': user['created_at']
        },
        'projects': [{
            'project_id': p['project_id'],
            'service_code': p['service_code'],
            'project_type': p['project_type'],
            'title': p['title'],
            'status': p['status'],
            'created_at': p['created_at']
        } for p in projects],
        'documents': [{
            'id': d['id'],
            'filename': d['original_filename'],
            'file_type': d['file_type'],
            'uploaded_at': d['uploaded_at']
        } for d in documents],
        'messages': [{
            'id': m['id'],
            'subject': m['subject'],
            'created_at': m['created_at']
        } for m in messages]
    })


@app.route('/api/admin/client/status', methods=['POST'])
@admin_required
def toggle_client_status():
    data = request.get_json()
    client_id = data.get('client_id')
    status = data.get('status')
    
    conn = sqlite3.connect('britech.db')
    c = conn.cursor()
    
    c.execute('SELECT full_name, email FROM users WHERE client_id = ?', (client_id,))
    user = c.fetchone()
    
    if not user:
        conn.close()
        return jsonify({'success': False, 'message': 'Client not found'})
    
    c.execute('UPDATE users SET status = ? WHERE client_id = ?', (status, client_id))
    conn.commit()
    conn.close()
    
    action = 'disabled' if status == 'disabled' else 'enabled'
    send_account_action_email(user[1], user[0], action)
    
    return jsonify({'success': True, 'message': f'Client account {action} successfully'})

@app.route('/api/admin/client/delete', methods=['POST'])
@admin_required
def delete_client():
    data = request.get_json()
    client_id = data.get('client_id')
    reason = data.get('reason', '')
    
    conn = sqlite3.connect('britech.db')
    c = conn.cursor()
    
    c.execute('SELECT full_name, email FROM users WHERE client_id = ?', (client_id,))
    user = c.fetchone()
    
    if not user:
        conn.close()
        return jsonify({'success': False, 'message': 'Client not found'})
    
    c.execute('DELETE FROM projects WHERE client_id = ?', (client_id,))
    c.execute('DELETE FROM documents WHERE client_id = ?', (client_id,))
    c.execute('DELETE FROM messages WHERE sender_id = ? OR recipient_id = ?', (client_id, client_id))
    c.execute('DELETE FROM invoices WHERE client_id = ?', (client_id,))
    c.execute('DELETE FROM receipts WHERE client_id = ?', (client_id,))
    c.execute('DELETE FROM users WHERE client_id = ?', (client_id,))
    
    conn.commit()
    conn.close()
    
    send_account_action_email(user[1], user[0], 'deleted', reason)
    
    return jsonify({'success': True, 'message': 'Client account deleted successfully'})


# ==================== MESSAGES ROUTES (FIXED) ====================
@app.route('/api/admin/messages')
@admin_required
def get_admin_messages():
    try:
        conn = sqlite3.connect('britech.db')
        c = conn.cursor()
        c.execute('''SELECT m.*, u.full_name FROM messages m
                     LEFT JOIN users u ON m.sender_id = u.client_id
                     WHERE recipient_type = "admin" OR sender_type = "admin"
                     ORDER BY created_at DESC''')
        messages = c.fetchall()
        conn.close()
        
        return jsonify({
            'success': True,  # ✅ FIXED
            'messages': [{
                'id': m[0],
                'sender_id': m[1],
                'sender_name': m[9] if len(m) > 9 and m[9] else 'Admin',
                'sender_type': m[2],
                'subject': m[5],
                'message': m[6],
                'read': m[7],
                'created_at': m[8],
                'from_name': m[9] if len(m) > 9 and m[2] == 'client' and m[9] else 'Admin'
            } for m in messages]
        })
    except Exception as e:
        print(f"Error loading messages: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'message': str(e),
            'messages': []
        }), 500

@app.route('/api/admin/profile')
@admin_required
def admin_profile():
    """Get admin profile info"""
    try:
        conn = sqlite3.connect('britech.db')
        c = conn.cursor()
        c.execute('SELECT client_id, full_name, email FROM users WHERE username = ?', ('CEO',))
        admin = c.fetchone()
        conn.close()
        
        if admin:
            return jsonify({
                'success': True,
                'client_id': admin[0],
                'full_name': admin[1],
                'email': admin[2]
            })
        else:
            return jsonify({'success': False, 'message': 'Admin not found'})
            
    except Exception as e:
        print(f"Error loading admin profile: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500
    

@app.route('/api/client/messages')
@login_required
def get_client_messages():
    conn = sqlite3.connect('britech.db')
    c = conn.cursor()
    c.execute('''SELECT * FROM messages 
                 WHERE sender_id = ? OR recipient_id = ? 
                 ORDER BY created_at DESC''',
              (session['client_id'], session['client_id']))
    messages = c.fetchall()
    conn.close()
    
    return jsonify({
        'messages': [{
            'id': m[0],
            'sender_type': m[2],
            'subject': m[5],
            'message': m[6],
            'read': m[7],
            'created_at': m[8],
            'is_sent': m[1] == session['client_id']
        } for m in messages]
    })

@app.route('/api/send-message', methods=['POST'])
@login_required
def send_message():
    data = request.get_json()
    
    conn = sqlite3.connect('britech.db')
    c = conn.cursor()
    
    if session.get('user_type') == 'admin':
        sender_type = 'admin'
        sender_id = 'ADMIN'
        recipient_type = 'client'
        recipient_id = data.get('recipient_id', 'ADMIN')
    else:
        sender_type = 'client'
        sender_id = session['client_id']
        recipient_type = 'admin'
        recipient_id = 'ADMIN'
    
    c.execute('''INSERT INTO messages 
                 (sender_id, sender_type, recipient_id, recipient_type, subject, message)
                 VALUES (?, ?, ?, ?, ?, ?)''',
              (sender_id, sender_type, recipient_id, recipient_type,
               data['subject'], data['message']))
    
    conn.commit()
    conn.close()
    
    return jsonify({'success': True, 'message': 'Message sent successfully'})

@app.route('/api/mark-message-read', methods=['POST'])
@login_required
def mark_message_read():
    data = request.get_json()
    message_id = data.get('message_id')
    
    conn = sqlite3.connect('britech.db')
    c = conn.cursor()
    c.execute('UPDATE messages SET read = 1 WHERE id = ?', (message_id,))
    conn.commit()
    conn.close()
    
    return jsonify({'success': True})

# ==================== DOCUMENTS ROUTES (FIXED) ====================
# @app.route('/api/admin/documents')
# @admin_required
# def get_all_documents():
#     try:
#         conn = sqlite3.connect('britech.db')
#         c = conn.cursor()
#         c.execute('''SELECT d.*, u.full_name FROM documents d
#                      LEFT JOIN users u ON d.client_id = u.client_id
#                      ORDER BY uploaded_at DESC''')
#         documents = c.fetchall()
#         conn.close()
        
#         return jsonify({
#             'success': True,  # ✅ FIXED
#             'documents': [{
#                 'id': d[0],
#                 'client_id': d[1],
#                 'client_name': d[8] if len(d) > 8 else d[1],
#                 'project_id': d[2],
#                 'filename': d[4],
#                 'file_path': d[5],
#                 'file_type': d[6],
#                 'uploaded_at': d[7]
#             } for d in documents]
#         })
#     except Exception as e:
#         print(f"Error loading documents: {e}")
#         import traceback
#         traceback.print_exc()
#         return jsonify({
#             'success': False,
#             'message': str(e),
#             'documents': []
#         }), 500

    
# @app.route('/api/client/documents')
# @login_required
# def get_documents():
#     conn = sqlite3.connect('britech.db')
#     c = conn.cursor()
#     c.execute('SELECT * FROM documents WHERE client_id = ? ORDER BY uploaded_at DESC',
#               (session.get('client_id'),))
#     documents = c.fetchall()
#     conn.close()
    
#     return jsonify({
#         'documents': [{
#             'id': d[0],
#             'project_id': d[2],
#             'filename': d[4],
#             'original_filename': d[3],
#             'file_path': d[5],
#             'file_type': d[6],
#             'uploaded_at': d[7]
#         } for d in documents]
#     })

# @app.route('/api/client/upload-document', methods=['POST'])
# @login_required
# def upload_document():
#     if 'file' not in request.files:
#         return jsonify({'success': False, 'message': 'No file uploaded'})
    
#     file = request.files['file']
#     project_id = request.form.get('project_id', '')
    
#     if file.filename == '':
#         return jsonify({'success': False, 'message': 'No file selected'})
    
#     if file and allowed_file(file.filename):
#         original_filename = secure_filename(file.filename)
#         timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
#         filename = f"{session.get('client_id')}_{timestamp}_{original_filename}"
#         filepath = os.path.join(app.config['UPLOAD_FOLDER'], 'documents', filename)
#         file.save(filepath)
        
#         conn = sqlite3.connect('britech.db')
#         c = conn.cursor()
#         c.execute('''INSERT INTO documents 
#                      (client_id, project_id, filename, original_filename, file_path, file_type)
#                      VALUES (?, ?, ?, ?, ?, ?)''',
#                   (session.get('client_id'), project_id or None, filename, original_filename,
#                    f'documents/{filename}', file.filename.rsplit('.', 1)[1].lower()))
#         conn.commit()
#         conn.close()
        
#         return jsonify({'success': True, 'message': 'Document uploaded successfully'})
    
#     return jsonify({'success': False, 'message': 'Invalid file type'})

# ==================== DOCUMENTS ROUTES - ENHANCED WITH PROJECT VALIDATION ====================

# Document type mappings
DOCUMENT_TYPES = {
    'contract': {'name': 'Contract/Agreement', 'extensions': ['pdf', 'doc', 'docx']},
    'proposal': {'name': 'Proposal', 'extensions': ['pdf', 'doc', 'docx']},
    'design': {'name': 'Design Files', 'extensions': ['pdf', 'png', 'jpg', 'jpeg', 'psd', 'ai', 'figma']},
    'code': {'name': 'Source Code', 'extensions': ['zip', 'rar', '7z', 'tar', 'gz']},
    'report': {'name': 'Report/Documentation', 'extensions': ['pdf', 'doc', 'docx', 'txt']},
    'invoice': {'name': 'Invoice/Receipt', 'extensions': ['pdf']},
    'other': {'name': 'Other', 'extensions': ['pdf', 'doc', 'docx', 'txt', 'zip', 'png', 'jpg']}
}

def validate_document_type(filename, doc_type):
    """Validate if file extension matches document type"""
    if not doc_type or doc_type not in DOCUMENT_TYPES:
        return False
    
    file_ext = filename.rsplit('.', 1)[1].lower() if '.' in filename else ''
    allowed_extensions = DOCUMENT_TYPES[doc_type]['extensions']
    
    return file_ext in allowed_extensions

@app.route('/api/admin/documents')
@admin_required
def get_all_documents():
    try:
        conn = sqlite3.connect('britech.db')
        c = conn.cursor()
        c.execute('''SELECT d.*, u.full_name, p.title FROM documents d
                     LEFT JOIN users u ON d.client_id = u.client_id
                     LEFT JOIN projects p ON d.project_id = p.project_id
                     ORDER BY uploaded_at DESC''')
        documents = c.fetchall()
        conn.close()
        
        return jsonify({
            'success': True,
            'documents': [{
                'id': d[0],
                'client_id': d[1],
                'client_name': d[8] if len(d) > 8 else d[1],
                'project_id': d[2],
                'project_title': d[9] if len(d) > 9 else 'N/A',
                'filename': d[4],
                'original_filename': d[3],
                'file_path': d[5],
                'file_type': d[6],
                'document_type': d[10] if len(d) > 10 else 'other',
                'uploaded_at': d[7]
            } for d in documents]
        })
    except Exception as e:
        print(f"Error loading documents: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'message': str(e),
            'documents': []
        }), 500

@app.route('/api/client/documents')
@login_required
def get_documents():
    conn = sqlite3.connect('britech.db')
    c = conn.cursor()
    c.execute('''SELECT d.*, p.title FROM documents d
                 LEFT JOIN projects p ON d.project_id = p.project_id
                 WHERE d.client_id = ? 
                 ORDER BY uploaded_at DESC''',
              (session.get('client_id'),))
    documents = c.fetchall()
    conn.close()
    
    return jsonify({
        'success': True,
        'documents': [{
            'id': d[0],
            'project_id': d[2],
            'project_title': d[11] if len(d) > 11 else 'N/A',
            'filename': d[4],
            'original_filename': d[3],
            'file_path': d[5],
            'file_type': d[6],
            'document_type': d[10] if len(d) > 10 else 'other',
            'uploaded_at': d[7]
        } for d in documents]
    })

@app.route('/api/client/check-projects')
@login_required
def check_client_projects():
    """Check if client has any projects"""
    try:
        conn = sqlite3.connect('britech.db')
        c = conn.cursor()
        c.execute('SELECT project_id, title, service_code FROM projects WHERE client_id = ? ORDER BY created_at DESC',
                  (session.get('client_id'),))
        projects = c.fetchall()
        conn.close()
        
        return jsonify({
            'success': True,
            'has_projects': len(projects) > 0,
            'projects': [{
                'project_id': p[0],
                'title': p[1],
                'service_code': p[2]
            } for p in projects]
        })
    except Exception as e:
        print(f"Error checking projects: {e}")
        return jsonify({
            'success': False,
            'has_projects': False,
            'projects': []
        })

@app.route('/api/client/upload-document', methods=['POST'])
@login_required
def client_upload_document():
    """Client uploads document - MUST have project"""
    try:
        if 'file' not in request.files:
            return jsonify({'success': False, 'message': 'No file uploaded'}), 400
        
        file = request.files['file']
        project_id = request.form.get('project_id')
        doc_type = request.form.get('document_type', 'other')
        
        print(f"📤 Upload request - File: {file.filename}, Project: {project_id}, Type: {doc_type}")
        
        # Validate inputs
        if not file or file.filename == '':
            return jsonify({'success': False, 'message': 'No file selected'}), 400
        
        if not project_id:
            return jsonify({'success': False, 'message': 'Project selection is required'}), 400
        
        # Verify project belongs to client
        conn = sqlite3.connect('britech.db')
        c = conn.cursor()
        c.execute('SELECT title FROM projects WHERE project_id = ? AND client_id = ?',
                  (project_id, session.get('client_id')))
        project = c.fetchone()
        
        if not project:
            conn.close()
            return jsonify({'success': False, 'message': 'Invalid project selected'}), 400
        
        # Validate file extension
        if not allowed_file(file.filename):
            conn.close()
            return jsonify({'success': False, 'message': 'Invalid file type'}), 400
        
        # Save file
        original_filename = secure_filename(file.filename)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{session.get('client_id')}_{timestamp}_{original_filename}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], 'documents', filename)
        file.save(filepath)
        
        print(f"✅ File saved: {filepath}")
        
        # Save to database
        c.execute('''INSERT INTO documents 
                     (client_id, project_id, filename, original_filename, file_path, file_type, document_type)
                     VALUES (?, ?, ?, ?, ?, ?, ?)''',
                  (session.get('client_id'), project_id, filename, original_filename,
                   f'documents/{filename}', file.filename.rsplit('.', 1)[1].lower(), doc_type))
        conn.commit()
        conn.close()
        
        print(f"✅ Document saved to database")
        
        return jsonify({
            'success': True,
            'message': f'Document uploaded successfully to project: {project[0]}'
        })
        
    except Exception as e:
        print(f"❌ Upload error: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500


@app.route('/api/admin/clients-with-projects')
@admin_required
def get_clients_with_projects():
    """Get all clients who have at least one project"""
    try:
        conn = sqlite3.connect('britech.db')
        c = conn.cursor()
        c.execute('''SELECT DISTINCT u.client_id, u.full_name, u.email,
                     COUNT(p.id) as project_count
                     FROM users u
                     INNER JOIN projects p ON u.client_id = p.client_id
                     WHERE u.username != "CEO"
                     GROUP BY u.client_id, u.full_name, u.email
                     ORDER BY u.full_name''')
        clients = c.fetchall()
        conn.close()
        
        return jsonify({
            'success': True,
            'clients': [{
                'client_id': c[0],
                'full_name': c[1],
                'email': c[2],
                'project_count': c[3]
            } for c in clients]
        })
    except Exception as e:
        print(f"Error loading clients: {e}")
        return jsonify({
            'success': False,
            'message': str(e),
            'clients': []
        }), 500


@app.route('/api/admin/client-projects/<client_id>')
@admin_required
def get_admin_client_projects(client_id):
    """Get projects for a specific client (admin view)"""
    try:
        conn = sqlite3.connect('britech.db')
        c = conn.cursor()
        
        # ✅ GET CLIENT NAME FIRST
        c.execute('SELECT full_name, email FROM users WHERE client_id = ?', (client_id,))
        client = c.fetchone()
        
        if not client:
            conn.close()
            return jsonify({
                'success': False,
                'message': 'Client not found'
            })
        
        client_name = client[0]
        client_email = client[1]
        
        # Get projects
        c.execute('''SELECT project_id, title, service_code, status 
                     FROM projects 
                     WHERE client_id = ? 
                     ORDER BY created_at DESC''',
                  (client_id,))
        projects = c.fetchall()
        conn.close()
        
        return jsonify({
            'success': True,
            'client_name': client_name,      # ✅ ADD THIS
            'client_email': client_email,    # ✅ ADD THIS
            'client_id': client_id,          # ✅ ADD THIS
            'projects': [{
                'project_id': p[0],
                'title': p[1],
                'service_code': p[2],
                'status': p[3]
            } for p in projects]
        })
    except Exception as e:
        print(f"Error loading projects: {e}")
        return jsonify({
            'success': False,
            'message': str(e),
            'projects': []
        }), 500
        

@app.route('/api/admin/upload-document', methods=['POST'])
@admin_required
def admin_upload_document():
    """Admin uploads document for a client's project"""
    try:
        if 'file' not in request.files:
            return jsonify({'success': False, 'message': 'No file uploaded'}), 400
        
        file = request.files['file']
        client_id = request.form.get('client_id')
        project_id = request.form.get('project_id')
        doc_type = request.form.get('document_type', 'other')
        
        print(f"📤 Admin upload - Client: {client_id}, Project: {project_id}, File: {file.filename}")
        
        # Validate inputs
        if not file or file.filename == '':
            return jsonify({'success': False, 'message': 'No file selected'}), 400
        
        if not client_id or not project_id:
            return jsonify({'success': False, 'message': 'Client and project are required'}), 400
        
        # Verify project belongs to client
        conn = sqlite3.connect('britech.db')
        c = conn.cursor()
        c.execute('''SELECT p.title, u.full_name, u.email 
                     FROM projects p
                     JOIN users u ON p.client_id = u.client_id
                     WHERE p.project_id = ? AND p.client_id = ?''',
                  (project_id, client_id))
        result = c.fetchone()
        
        if not result:
            conn.close()
            return jsonify({'success': False, 'message': 'Invalid project or client'}), 400
        
        project_title = result[0]
        client_name = result[1]
        client_email = result[2]
        
        # Validate file type
        if not allowed_file(file.filename):
            conn.close()
            return jsonify({'success': False, 'message': 'Invalid file type'}), 400
        
        # Save file
        original_filename = secure_filename(file.filename)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"ADMIN_{client_id}_{timestamp}_{original_filename}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], 'documents', filename)
        file.save(filepath)
        
        print(f"✅ Admin file saved: {filepath}")
        
        # Save to database
        c.execute('''INSERT INTO documents 
                     (client_id, project_id, filename, original_filename, file_path, file_type, document_type)
                     VALUES (?, ?, ?, ?, ?, ?, ?)''',
                  (client_id, project_id, filename, original_filename,
                   f'documents/{filename}', file.filename.rsplit('.', 1)[1].lower(), doc_type))
        conn.commit()
        conn.close()
        
        print(f"✅ Admin document saved to database")
        
        # Send notification email to client
        try:
            msg = Message(
                f'New Document Uploaded - {project_title}',
                recipients=[client_email]
            )
            msg.html = f"""
            <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
                <h2 style="color: #667eea;">New Document Available</h2>
                <p>Dear {client_name},</p>
                <p>A new document has been uploaded to your project:</p>
                <div style="background: #f7fafc; padding: 20px; border-radius: 8px; margin: 20px 0;">
                    <p><strong>Project:</strong> {project_title}</p>
                    <p><strong>Document:</strong> {original_filename}</p>
                </div>
                <p>You can view and download this document from your client portal.</p>
                <hr style="margin: 30px 0; border: none; border-top: 1px solid #e2e8f0;">
                <p style="color: #718096; font-size: 12px;">BriTech Prime</p>
            </div>
            """
            mail.send(msg)
            print(f"✅ Email sent to {client_email}")
        except Exception as e:
            print(f"⚠️ Email error: {e}")
        
        return jsonify({
            'success': True,
            'message': f'Document uploaded successfully to {project_title}'
        })
        
    except Exception as e:
        print(f"❌ Admin upload error: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500
    
    
@app.route('/api/document-types')
def get_document_types():
    """Get available document types"""
    return jsonify({
        'success': True,
        'types': [{
            'value': key,
            'name': value['name'],
            'extensions': value['extensions']
        } for key, value in DOCUMENT_TYPES.items()]
    })


# ==================== PROJECTS ROUTES ====================
@app.route('/api/client/projects')
@login_required
def get_client_projects():
    """Get client projects with real-time status"""
    conn = sqlite3.connect('britech.db')
    c = conn.cursor()
    c.execute('''SELECT project_id, service_code, project_type, title, description, 
                 amount_range, status, created_at 
                 FROM projects 
                 WHERE client_id = ? 
                 ORDER BY created_at DESC''', 
              (session['client_id'],))
    projects = c.fetchall()
    conn.close()
    
    return jsonify({
        'success': True,
        'projects': [{
            'project_id': p[0],
            'service_code': p[1],
            'project_type': p[2],
            'title': p[3],
            'description': p[4],
            'amount_range': p[5],
            'status': p[6],  # Real-time status
            'created_at': p[7]
        } for p in projects]
    })

@app.route('/api/client/create-project', methods=['POST'])
@login_required
def create_project():
    data = request.get_json()
    
    conn = sqlite3.connect('britech.db')
    c = conn.cursor()
    
    # Get the count of existing projects for this client
    c.execute('SELECT COUNT(*) FROM projects WHERE client_id = ?', (session['client_id'],))
    project_count = c.fetchone()[0] + 1
    
    # Generate project ID with sequential number
    project_id = f"{session['client_id']}-PROJECT{project_count}"
    
    # Get user's service code for first project
    c.execute('SELECT service_code FROM users WHERE client_id = ?', (session['client_id'],))
    user_service = c.fetchone()[0]
    
    # Use provided service or default to user's service
    service_code = data.get('service_code', user_service)
    
    c.execute('''INSERT INTO projects 
                 (project_id, client_id, service_code, project_type, title, description, amount_range)
                 VALUES (?, ?, ?, ?, ?, ?, ?)''',
              (project_id, session['client_id'], service_code, data['project_type'],
               data['title'], data['description'], data['amount_range']))
    
    conn.commit()
    conn.close()
    
    return jsonify({
        'success': True, 
        'project_id': project_id,
        'project_number': project_count
    })

# Add these routes to your app.py file (after line 850, in the PROJECTS section)

# ==================== ENHANCED PROJECT ROUTES ====================

@app.route('/api/client/next-project-number')
@login_required
def get_next_project_number():
    """Get next project number for this client and their service"""
    try:
        conn = sqlite3.connect('britech.db')
        c = conn.cursor()
        
        # Get user's service code
        c.execute('SELECT service_code FROM users WHERE id = ?', (session['user_id'],))
        user = c.fetchone()
        
        if not user:
            conn.close()
            return jsonify({'success': False, 'message': 'User not found'})
        
        service_code = user[0]
        
        # Count existing projects for this client
        c.execute('SELECT COUNT(*) FROM projects WHERE client_id = ?', (session['client_id'],))
        project_count = c.fetchone()[0] + 1
        
        # Generate project prefix
        project_prefix = f"PROJECT{project_count:03d}-{service_code}-"
        
        conn.close()
        
        return jsonify({
            'success': True,
            'prefix': project_prefix,
            'service_code': service_code,
            'project_number': project_count
        })
        
    except Exception as e:
        print(f"Error getting project number: {e}")
        return jsonify({'success': False, 'message': str(e)})


@app.route('/api/client/create-project', methods=['POST'])
@login_required
def create_client_project():
    """Enhanced project creation with notifications"""
    try:
        data = request.get_json()
        
        conn = sqlite3.connect('britech.db')
        c = conn.cursor()
        
        # Get user info
        c.execute('SELECT service_code, full_name, email FROM users WHERE client_id = ?', 
                  (session['client_id'],))
        user = c.fetchone()
        
        if not user:
            conn.close()
            return jsonify({'success': False, 'message': 'User not found'})
        
        service_code = user[0]
        client_name = user[1]
        client_email = user[2]
        
        # Get project count
        c.execute('SELECT COUNT(*) FROM projects WHERE client_id = ?', (session['client_id'],))
        project_count = c.fetchone()[0] + 1
        
        # Generate project ID
        project_id = f"{session['client_id']}-PROJECT{project_count}"
        
        # Insert project
        c.execute('''INSERT INTO projects 
                     (project_id, client_id, service_code, project_type, title, 
                      description, amount_range, status)
                     VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
                  (project_id, session['client_id'], service_code, data['project_type'],
                   data['title'], data['description'], data['amount_range'], 'pending'))
        
        conn.commit()
        conn.close()
        
        # Send notification email to admin
        try:
            msg = Message(
                f'New Project Created - {project_id}',
                recipients=['connect.britechprime@gmail.com']
            )
            msg.html = f"""
            <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
                <h2 style="color: #667eea;">New Project Submission</h2>
                <div style="background: #f7fafc; padding: 20px; border-radius: 8px; margin: 20px 0;">
                    <p><strong>Project ID:</strong> {project_id}</p>
                    <p><strong>Client:</strong> {client_name} ({session['client_id']})</p>
                    <p><strong>Service:</strong> {service_code}</p>
                    <p><strong>Title:</strong> {data['title']}</p>
                    <p><strong>Type:</strong> {data['project_type']}</p>
                    <p><strong>Budget:</strong> {data['amount_range']}</p>
                    <p><strong>Description:</strong> {data['description']}</p>
                </div>
                <p>Please review and respond to this project request.</p>
                <hr style="margin: 30px 0; border: none; border-top: 1px solid #e2e8f0;">
                <p style="color: #718096; font-size: 12px;">BriTech Prime Admin Portal</p>
            </div>
            """
            mail.send(msg)
        except Exception as e:
            print(f"Email error: {e}")
        
        return jsonify({
            'success': True,
            'project_id': project_id,
            'project_number': project_count
        })
        
    except Exception as e:
        print(f"Error creating project: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)})


@app.route('/api/client/delete-project', methods=['POST'])
@login_required
def delete_client_project():
    """Delete a project"""
    try:
        data = request.get_json()
        project_id = data.get('project_id')
        
        conn = sqlite3.connect('britech.db')
        c = conn.cursor()
        
        # Verify ownership
        c.execute('SELECT client_id, title FROM projects WHERE project_id = ?', (project_id,))
        project = c.fetchone()
        
        if not project:
            conn.close()
            return jsonify({'success': False, 'message': 'Project not found'})
        
        if project[0] != session['client_id']:
            conn.close()
            return jsonify({'success': False, 'message': 'Unauthorized'})
        
        # Delete project
        c.execute('DELETE FROM projects WHERE project_id = ?', (project_id,))
        
        # Delete associated documents
        c.execute('DELETE FROM documents WHERE project_id = ?', (project_id,))
        
        conn.commit()
        conn.close()
        
        return jsonify({'success': True, 'message': 'Project deleted successfully'})
        
    except Exception as e:
        print(f"Error deleting project: {e}")
        return jsonify({'success': False, 'message': str(e)})


@app.route('/api/admin/create-project', methods=['POST'])
@admin_required
def admin_create_project():
    """Admin creates project for a client"""
    try:
        data = request.get_json()
        client_id = data.get('client_id')
        
        conn = sqlite3.connect('britech.db')
        c = conn.cursor()
        
        # Get client info
        c.execute('SELECT full_name, email, service_code FROM users WHERE client_id = ?', 
                  (client_id,))
        client = c.fetchone()
        
        if not client:
            conn.close()
            return jsonify({'success': False, 'message': 'Client not found'})
        
        client_name = client[0]
        client_email = client[1]
        default_service = client[2]
        
        # Use provided service or default
        service_code = data.get('service_code', default_service)
        
        # Get project count for this client
        c.execute('SELECT COUNT(*) FROM projects WHERE client_id = ?', (client_id,))
        project_count = c.fetchone()[0] + 1
        
        # Generate project ID
        project_id = f"{client_id}-PROJECT{project_count}"
        
        # Insert project
        c.execute('''INSERT INTO projects 
                     (project_id, client_id, service_code, project_type, title, 
                      description, amount_range, status)
                     VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
                  (project_id, client_id, service_code, data['project_type'],
                   data['title'], data['description'], data.get('amount_range', 'TBD'), 
                   data.get('status', 'active')))
        
        conn.commit()
        conn.close()
        
        # Send notification email to client
        try:
            msg = Message(
                f'New Project Assigned - {project_id}',
                recipients=[client_email]
            )
            msg.html = f"""
            <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
                <h2 style="color: #667eea;">New Project Assigned to You</h2>
                <p>Dear {client_name},</p>
                <p>A new project has been created for your account:</p>
                <div style="background: #f7fafc; padding: 20px; border-radius: 8px; margin: 20px 0; border-left: 4px solid #667eea;">
                    <p><strong>Project ID:</strong> {project_id}</p>
                    <p><strong>Service:</strong> {service_code}</p>
                    <p><strong>Title:</strong> {data['title']}</p>
                    <p><strong>Type:</strong> {data['project_type']}</p>
                    <p><strong>Description:</strong> {data['description']}</p>
                </div>
                <p>You can view this project in your client portal.</p>
                <p>If you have any questions, please contact our support team.</p>
                <hr style="margin: 30px 0; border: none; border-top: 1px solid #e2e8f0;">
                <p style="color: #718096; font-size: 12px;">BriTech Prime - Innovating Your Digital Future</p>
            </div>
            """
            mail.send(msg)
        except Exception as e:
            print(f"Email error: {e}")
        
        return jsonify({
            'success': True,
            'project_id': project_id,
            'message': 'Project created and client notified'
        })
        
    except Exception as e:
        print(f"Error creating project: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)})


@app.route('/api/admin/update-project-status', methods=['POST'])
@admin_required
def update_project_status():
    """Admin updates project status"""
    try:
        data = request.get_json()
        project_id = data.get('project_id')
        new_status = data.get('status')
        
        conn = sqlite3.connect('britech.db')
        c = conn.cursor()
        
        # Get project and client info
        c.execute('''SELECT p.title, p.client_id, u.full_name, u.email 
                     FROM projects p 
                     JOIN users u ON p.client_id = u.client_id 
                     WHERE p.project_id = ?''', (project_id,))
        project = c.fetchone()
        
        if not project:
            conn.close()
            return jsonify({'success': False, 'message': 'Project not found'})
        
        project_title = project[0]
        client_name = project[2]
        client_email = project[3]
        
        # Update status
        c.execute('UPDATE projects SET status = ? WHERE project_id = ?', 
                  (new_status, project_id))
        conn.commit()
        conn.close()
        
        # Send notification to client
        status_messages = {
            'active': 'has been activated and is now in progress',
            'completed': 'has been completed successfully',
            'on-hold': 'has been put on hold temporarily',
            'cancelled': 'has been cancelled'
        }
        
        try:
            msg = Message(
                f'Project Status Update - {project_id}',
                recipients=[client_email]
            )
            msg.html = f"""
            <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
                <h2 style="color: #667eea;">Project Status Update</h2>
                <p>Dear {client_name},</p>
                <p>Your project <strong>"{project_title}"</strong> (ID: {project_id}) {status_messages.get(new_status, 'status has been updated')}.</p>
                <div style="background: #f7fafc; padding: 15px; border-radius: 8px; margin: 20px 0;">
                    <p style="margin: 0;"><strong>New Status:</strong> <span style="color: #667eea; text-transform: uppercase;">{new_status}</span></p>
                </div>
                <p>You can view more details in your client portal.</p>
                <hr style="margin: 30px 0; border: none; border-top: 1px solid #e2e8f0;">
                <p style="color: #718096; font-size: 12px;">BriTech Prime</p>
            </div>
            """
            mail.send(msg)
        except Exception as e:
            print(f"Email error: {e}")
        
        return jsonify({'success': True, 'message': 'Status updated and client notified'})
        
    except Exception as e:
        print(f"Error updating status: {e}")
        return jsonify({'success': False, 'message': str(e)})


@app.route('/api/admin/delete-project', methods=['POST'])
@admin_required
def admin_delete_project():
    """Admin deletes a project"""
    try:
        data = request.get_json()
        project_id = data.get('project_id')
        
        conn = sqlite3.connect('britech.db')
        c = conn.cursor()
        
        # Get project info for notification
        c.execute('''SELECT p.title, p.client_id, u.full_name, u.email 
                     FROM projects p 
                     JOIN users u ON p.client_id = u.client_id 
                     WHERE p.project_id = ?''', (project_id,))
        project = c.fetchone()
        
        if project:
            project_title = project[0]
            client_name = project[2]
            client_email = project[3]
            
            # Send notification before deleting
            try:
                msg = Message(
                    f'Project Deleted - {project_id}',
                    recipients=[client_email]
                )
                msg.html = f"""
                <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
                    <h2 style="color: #f56565;">Project Deleted</h2>
                    <p>Dear {client_name},</p>
                    <p>Your project <strong>"{project_title}"</strong> (ID: {project_id}) has been removed from the system.</p>
                    <p>If you have any questions about this action, please contact our support team.</p>
                    <hr style="margin: 30px 0; border: none; border-top: 1px solid #e2e8f0;">
                    <p style="color: #718096; font-size: 12px;">BriTech Prime</p>
                </div>
                """
                mail.send(msg)
            except Exception as e:
                print(f"Email error: {e}")
        
        # Delete project and associated data
        c.execute('DELETE FROM projects WHERE project_id = ?', (project_id,))
        c.execute('DELETE FROM documents WHERE project_id = ?', (project_id,))
        
        conn.commit()
        conn.close()
        
        return jsonify({'success': True, 'message': 'Project deleted successfully'})
        
    except Exception as e:
        print(f"Error deleting project: {e}")
        return jsonify({'success': False, 'message': str(e)})
    
@app.route('/api/client/check-projects')
@login_required
def check_client_projects_for_upload():
    """Check if client has any projects for document upload"""
    try:
        conn = sqlite3.connect('britech.db')
        c = conn.cursor()
        c.execute('''SELECT project_id, title, service_code, status 
                     FROM projects 
                     WHERE client_id = ? 
                     ORDER BY created_at DESC''',
                  (session.get('client_id'),))
        projects = c.fetchall()
        conn.close()
        
        return jsonify({
            'success': True,
            'has_projects': len(projects) > 0,
            'projects': [{
                'project_id': p[0],
                'title': p[1],
                'service_code': p[2],
                'status': p[3]
            } for p in projects]
        })
    except Exception as e:
        print(f"Error checking projects: {e}")
        return jsonify({
            'success': False,
            'has_projects': False,
            'projects': []
        })


# ==================== INVOICES ROUTES (FIXED) ====================
@app.route('/api/admin/create-invoice', methods=['POST'])
@admin_required
def create_invoice():
    data = request.get_json()
    
    conn = sqlite3.connect('britech.db')
    c = conn.cursor()
    
    # Get client details
    c.execute('SELECT full_name, email, service_code FROM users WHERE client_id = ?', 
              (data['client_id'],))
    client = c.fetchone()
    
    if not client:
        conn.close()
        return jsonify({'success': False, 'message': 'Client not found'})
    
    # Check if client has any projects
    c.execute('SELECT COUNT(*), service_code FROM projects WHERE client_id = ? GROUP BY service_code ORDER BY created_at DESC LIMIT 1', 
              (data['client_id'],))
    project_info = c.fetchone()
    
    # Determine service type
    if project_info and project_info[0] > 0:
        service_type = data.get('service_type', project_info[1])
    else:
        service_type = data.get('service_type', client[2])
    
    invoice_number = f"INV-{data['client_id']}-{datetime.now().strftime('%Y%m%d%H%M%S')}"
    
    c.execute('''INSERT INTO invoices 
                 (invoice_number, client_id, client_name, client_email, service_type, 
                  amount, currency, status, due_date, created_at)
                 VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
              (invoice_number, data['client_id'], client[0], client[1], 
               service_type, data['amount'], data['currency'],
               'pending', data.get('due_date'), datetime.now()))
    
    conn.commit()
    conn.close()
    
    send_invoice_email(client[1], client[0], invoice_number, data['amount'], data['currency'])
    
    return jsonify({
        'success': True,
        'invoice_number': invoice_number,
        'message': 'Invoice created and sent successfully',
        'service_type': service_type
    })

@app.route('/api/admin/client-service/<client_id>')
@admin_required
def get_client_service_info(client_id):
    conn = sqlite3.connect('britech.db')
    c = conn.cursor()
    
    # Get client's default service
    c.execute('SELECT service_code, full_name, email FROM users WHERE client_id = ?', (client_id,))
    client = c.fetchone()
    
    # Get project count and latest service
    c.execute('''SELECT COUNT(*), 
                 (SELECT service_code FROM projects WHERE client_id = ? ORDER BY created_at DESC LIMIT 1) as latest_service
                 FROM projects WHERE client_id = ?''', (client_id, client_id))
    project_data = c.fetchone()
    
    conn.close()
    
    if not client:
        return jsonify({'success': False})
    
    return jsonify({
        'success': True,
        'client_name': client[1],
        'client_email': client[2],
        'default_service': client[0],
        'project_count': project_data[0] if project_data else 0,
        'latest_service': project_data[1] if project_data and project_data[1] else client[0],
        'has_projects': project_data[0] > 0 if project_data else False
    })

@app.route('/api/admin/invoices')
@admin_required
def get_all_invoices():
    try:
        conn = sqlite3.connect('britech.db')
        c = conn.cursor()
        c.execute('SELECT * FROM invoices ORDER BY created_at DESC')
        invoices = c.fetchall()
        conn.close()
        
        return jsonify({
            'success': True,  # ✅ FIXED
            'invoices': [{
                'id': inv[0],
                'invoice_number': inv[1],
                'client_id': inv[2],
                'client_name': inv[3],
                'client_email': inv[4],
                'service_type': inv[5],
                'amount': inv[6],
                'currency': inv[7],
                'status': inv[8],
                'due_date': inv[9],
                'created_at': inv[12],
                'paid_at': inv[13] if len(inv) > 13 else None
            } for inv in invoices]
        })
    except Exception as e:
        print(f"Error loading invoices: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'message': str(e),
            'invoices': []
        }), 500

@app.route('/api/client/invoices')
@login_required
def get_client_invoices():
    conn = sqlite3.connect('britech.db')
    c = conn.cursor()
    c.execute('SELECT * FROM invoices WHERE client_id = ? ORDER BY created_at DESC',
              (session['client_id'],))
    invoices = c.fetchall()
    conn.close()
    
    return jsonify({
        'invoices': [{
            'id': inv[0],
            'invoice_number': inv[1],
            'service_type': inv[5],
            'amount': inv[6],
            'currency': inv[7],
            'status': inv[8],
            'due_date': inv[9],
            'created_at': inv[12],
            'paid_at': inv[13] if len(inv) > 13 else None
        } for inv in invoices]
    })

@app.route('/api/invoice/<invoice_number>')
@login_required
def get_invoice(invoice_number):
    conn = sqlite3.connect('britech.db')
    c = conn.cursor()
    c.execute('SELECT * FROM invoices WHERE invoice_number = ?', (invoice_number,))
    invoice = c.fetchone()
    conn.close()
    
    if not invoice:
        return jsonify({'success': False, 'message': 'Invoice not found'})
    
    return jsonify({
        'success': True,
        'invoice': {
            'invoice_number': invoice[1],
            'client_name': invoice[3],
            'client_email': invoice[4],
            'service_type': invoice[5],
            'amount': invoice[6],
            'currency': invoice[7],
            'status': invoice[8],
            'due_date': invoice[9],
            'created_at': invoice[12]
        }
    })

@app.route('/api/admin/revenue-stats')
@admin_required
def get_revenue_stats():
    try:
        conn = sqlite3.connect('britech.db')
        c = conn.cursor()
        
        c.execute("SELECT COALESCE(SUM(amount), 0) FROM invoices WHERE status = 'paid'")
        total_revenue = c.fetchone()[0] or 0
        
        current_month = datetime.now().strftime('%Y-%m')
        c.execute("SELECT COALESCE(SUM(amount), 0) FROM invoices WHERE status = 'paid' AND strftime('%Y-%m', paid_at) = ?",
                  (current_month,))
        monthly_revenue = c.fetchone()[0] or 0
        
        c.execute("SELECT COUNT(*) FROM invoices WHERE status = 'pending'")
        pending_count = c.fetchone()[0]
        
        conn.close()
        
        return jsonify({
            'success': True,  # ✅ FIXED
            'total_revenue': float(total_revenue),
            'monthly_revenue': float(monthly_revenue),
            'pending_invoices': pending_count
        })
    except Exception as e:
        print(f"Error loading revenue stats: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'message': str(e),
            'total_revenue': 0,
            'monthly_revenue': 0,
            'pending_invoices': 0
        }), 500

# ==================== RECEIPTS ROUTES (FIXED) ====================
@app.route('/api/admin/receipts')
@admin_required
def get_all_receipts():
    try:
        conn = sqlite3.connect('britech.db')
        c = conn.cursor()
        c.execute('SELECT * FROM receipts ORDER BY created_at DESC')
        receipts = c.fetchall()
        conn.close()
        
        return jsonify({
            'success': True,  # ✅ FIXED
            'receipts': [{
                'receipt_number': r[1],
                'invoice_number': r[2],
                'client_id': r[3],
                'amount': r[4],
                'currency': r[5],
                'payment_method': r[6],
                'transaction_id': r[7],
                'created_at': r[8]
            } for r in receipts]
        })
    except Exception as e:
        print(f"Error loading receipts: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'message': str(e),
            'receipts': []
        }), 500

@app.route('/api/client/receipts')
@login_required
def get_client_receipts():
    conn = sqlite3.connect('britech.db')
    c = conn.cursor()
    c.execute('SELECT * FROM receipts WHERE client_id = ? ORDER BY created_at DESC',
              (session['client_id'],))
    receipts = c.fetchall()
    conn.close()
    
    return jsonify({
        'receipts': [{
            'receipt_number': r[1],
            'invoice_number': r[2],
            'amount': r[4],
            'currency': r[5],
            'payment_method': r[6],
            'transaction_id': r[7],
            'created_at': r[8]
        } for r in receipts]
    })

@app.route('/api/client/submit-payment', methods=['POST'])
@login_required
def submit_payment():
    data = request.get_json()
    invoice_number = data.get('invoice_number')
    payment_method = data.get('payment_method')
    transaction_id = data.get('transaction_id')
    amount = data.get('amount')
    currency = data.get('currency')
    
    conn = sqlite3.connect('britech.db')
    c = conn.cursor()
    
    c.execute('SELECT * FROM invoices WHERE invoice_number = ? AND status = "pending"', (invoice_number,))
    invoice = c.fetchone()
    
    if not invoice:
        conn.close()
        return jsonify({'success': False, 'message': 'Invoice not found or already paid'})
    
    receipt_number = f"RCP-{session['client_id']}-{datetime.now().strftime('%Y%m%d%H%M%S')}"
    
    c.execute('''UPDATE invoices 
                 SET status = "paid", payment_method = ?, transaction_id = ?, paid_at = ?
                 WHERE invoice_number = ?''',
              (payment_method, transaction_id, datetime.now(), invoice_number))
    
    c.execute('''INSERT INTO receipts 
                 (receipt_number, invoice_number, client_id, amount, currency, payment_method, transaction_id)
                 VALUES (?, ?, ?, ?, ?, ?, ?)''',
              (receipt_number, invoice_number, session['client_id'], amount, currency, 
               payment_method, transaction_id))
    
    c.execute('SELECT full_name, email FROM users WHERE client_id = ?', (session['client_id'],))
    client = c.fetchone()
    
    conn.commit()
    conn.close()
    
    if client:
        send_payment_confirmation_email(client[1], client[0], receipt_number, amount, currency, payment_method)
        send_admin_payment_notification(client[0], receipt_number, amount, currency)
    
    return jsonify({
        'success': True,
        'receipt_number': receipt_number,
        'message': 'Payment submitted successfully'
    })

@app.route('/api/client/receipt/<invoice_number>')
@login_required
def get_client_receipt(invoice_number):
    conn = sqlite3.connect('britech.db')
    c = conn.cursor()  # ← Added "c = " here
    c.execute('SELECT * FROM receipts WHERE invoice_number = ? AND client_id = ?',
              (invoice_number, session['client_id']))
    receipt = c.fetchone()
    conn.close()
    
    if not receipt:
        return jsonify({'success': False, 'message': 'Receipt not found'})
    
    return jsonify({
        'success': True,
        'receipt': {
            'receipt_number': receipt[1],
            'invoice_number': receipt[2],
            'amount': receipt[4],
            'currency': receipt[5],
            'payment_method': receipt[6],
            'transaction_id': receipt[7],
            'created_at': receipt[8]
        }
    })
# ==================== CLIENT PROFILE ROUTES ====================
@app.route('/api/client/profile')
@login_required
def client_profile():
    conn = sqlite3.connect('britech.db')
    c = conn.cursor()
    c.execute('SELECT * FROM users WHERE id = ?', (session['user_id'],))
    user = c.fetchone()
    conn.close()
    
    if not user:
        return jsonify({'success': False})
    
    # Calculate member since (formatted)
    member_since = 'N/A'
    if user[23]:  # created_at field
        try:
            created_date = datetime.strptime(user[23], '%Y-%m-%d %H:%M:%S')
            member_since = created_date.strftime('%B %d, %Y')
        except:
            member_since = user[23]
    
    # Get service type name
    service_codes = {
        'WD': 'Web Development',
        'AD': 'App Development',
        'UX': 'UI/UX Design',
        'HS': 'Hosting',
        'MT': 'Maintenance',
        'ADMIN': 'Administrator'
    }
    service_type = service_codes.get(user[8], user[8])
    
    return jsonify({
        'success': True,
        'client_id': user[1],
        'full_name': user[2],
        'email': user[3],
        'phone': user[4],
        'id_number': user[5],
        'username': user[6],
        'service_code': user[8],
        'service_type': service_type,
        'account_type': user[9],
        'status': user[20],
        'gender': user[17],
        'date_of_birth': user[16],
        'profile_picture': user[22] if user[22] else None,
        'business_name': user[10] if user[9] == 'business' else None,
        'business_type': user[11] if user[9] == 'business' else None,
        'address': user[18] if user[9] == 'individual' else user[12],
        'created_at': user[23],
        'member_since': member_since,
        'email_verified': bool(user[24]) if len(user) > 24 else True,
        'phone_verified': bool(user[25]) if len(user) > 25 else False,
        'last_login': user[26] if len(user) > 26 else None
    })

@app.route('/api/client/stats')
@login_required
def client_stats():
    conn = sqlite3.connect('britech.db')
    c = conn.cursor()
    
    c.execute('SELECT COUNT(*) FROM projects WHERE client_id = ?', (session['client_id'],))
    total_projects = c.fetchone()[0]
    
    c.execute('SELECT COUNT(*) FROM messages WHERE recipient_id = ? AND read = 0',
              (session['client_id'],))
    unread_messages = c.fetchone()[0]
    
    c.execute('SELECT COUNT(*) FROM documents WHERE client_id = ?', (session['client_id'],))
    total_documents = c.fetchone()[0]
    
    c.execute('SELECT COUNT(*) FROM invoices WHERE client_id = ? AND status = "pending"',
              (session['client_id'],))
    pending_invoices = c.fetchone()[0]
    
    conn.close()
    
    return jsonify({
        'total_projects': total_projects,
        'unread_messages': unread_messages,
        'total_documents': total_documents,
        'pending_invoices': pending_invoices
    })

@app.route('/api/client/update-profile', methods=['POST'])
@login_required
def update_profile():
    data = request.get_json()
    field = data.get('field')
    value = data.get('value')
    
    conn = sqlite3.connect('britech.db')
    c = conn.cursor()
    c.execute('SELECT email, full_name FROM users WHERE id = ?', (session['user_id'],))
    user = c.fetchone()
    
    code = generate_verification_code()
    expiry = datetime.now() + timedelta(minutes=10)
    
    c.execute('INSERT INTO verification_codes (email, code, expiry_time, purpose) VALUES (?, ?, ?, ?)', 
              (user[0], code, expiry, 'update'))
    conn.commit()
    conn.close()
    
    email_sent = send_verification_email(user[0], user[1], code, 'update')
    
    session['pending_update'] = {'field': field, 'value': value}
    
    return jsonify({
        'success': True,
        'needs_verification': True,
        'code_for_testing': code if not email_sent else None
    })

@app.route('/api/client/verify-update', methods=['POST'])
@login_required
def verify_update():
    data = request.get_json()
    code = data.get('code')
    current_password = data.get('current_password')
    
    conn = sqlite3.connect('britech.db')
    c = conn.cursor()
    c.execute('SELECT email, password FROM users WHERE id = ?', (session['user_id'],))
    user = c.fetchone()
    
    if not check_password_hash(user[1], current_password):
        conn.close()
        return jsonify({'success': False, 'message': 'Incorrect password'})
    
    c.execute('''SELECT * FROM verification_codes 
                 WHERE email = ? AND code = ? AND verified = 0 AND purpose = "update"
                 ORDER BY created_at DESC LIMIT 1''', (user[0], code))
    verification = c.fetchone()
    
    if not verification:
        conn.close()
        return jsonify({'success': False, 'message': 'Invalid verification code'})
    
    expiry = datetime.strptime(verification[3], '%Y-%m-%d %H:%M:%S.%f')
    if datetime.now() > expiry:
        conn.close()
        return jsonify({'success': False, 'message': 'Verification code expired'})
    
    pending_update = session.get('pending_update')
    if pending_update:
        field = pending_update['field']
        value = pending_update['value']
        
        if field == 'password':
            value = generate_password_hash(value)
        
        c.execute(f'UPDATE users SET {field} = ? WHERE id = ?', (value, session['user_id']))
        c.execute('UPDATE verification_codes SET verified = 1 WHERE id = ?', (verification[0],))
        conn.commit()
        
        session.pop('pending_update', None)
    
    conn.close()
    
    return jsonify({'success': True, 'message': 'Profile updated successfully'})

@app.route('/api/client/upload-profile-picture', methods=['POST'])
@login_required
def upload_profile_picture():
    if 'file' not in request.files:
        return jsonify({'success': False, 'message': 'No file uploaded'})
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'success': False, 'message': 'No file selected'})
    
    if file and allowed_file(file.filename):
        filename = secure_filename(f"{session['client_id']}_{datetime.now().timestamp()}.{file.filename.rsplit('.', 1)[1]}")
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], 'profiles', filename)
        file.save(filepath)
        
        conn = sqlite3.connect('britech.db')
        c = conn.cursor()
        c.execute('UPDATE users SET profile_picture = ? WHERE id = ?', 
                  (f'profiles/{filename}', session['user_id']))
        conn.commit()
        conn.close()
        
        return jsonify({'success': True, 'filename': f'profiles/{filename}'})
    
    return jsonify({'success': False, 'message': 'Invalid file type'})

# ==================== M-PESA BACKEND ENDPOINTS ====================
@app.route('/api/mpesa/stk-push', methods=['POST'])
@login_required
def mpesa_stk_push():
    # Your M-Pesa STK Push implementation
    # This requires M-Pesa API credentials
    data = request.get_json()
    # Implement actual M-Pesa API call here
    return jsonify({'success': True, 'CheckoutRequestID': 'test-123', 'MerchantRequestID': 'test-456'})

@app.route('/api/mpesa/query', methods=['POST'])
@login_required
def mpesa_query():
    # Query M-Pesa transaction status
    data = request.get_json()
    # Implement actual M-Pesa query here
    return jsonify({'success': True, 'ResultCode': '0', 'MpesaReceiptNumber': 'TEST123'})

# ==================== INTASEND BACKEND ENDPOINTS ====================
# ==================== INTASEND BACKEND ENDPOINTS ====================
# ==================== INTASEND BACKEND ENDPOINTS - FIXED ====================

# ==================== INTASEND BACKEND ENDPOINTS - FIXED ====================

# ==================== INTASEND BACKEND - COMPLETE FIX ====================
# The issue: IntaSend's checkout API uses public_key in JSON body, NOT Bearer token
# /api/intasend/create-checkout
# Add 'payment_method' parameter to force card-only

# Add these endpoints to your Flask app.py (after line 850)

@app.route('/api/intasend/create-checkout', methods=['POST'])
def create_intasend_checkout():
    """Create IntaSend checkout session"""
    try:
        data = request.json
        
        # Get payment method filter
        payment_method = data.get('payment_method', 'ALL')
        
        # Prepare checkout data
        checkout_data = {
            "public_key": "ISPubKey_live_701b526c-5727-49e6-9b9e-da6f58c648e7",
            "amount": data['amount'],
            "currency": data['currency'],
            "email": data['email'],
            "phone_number": data['phone'],
            "api_ref": data['invoice_number'],
            "first_name": data['customer_name'].split()[0],
            "last_name": " ".join(data['customer_name'].split()[1:]) or "-"
        }
        
        # Force card-only payments if requested
        if payment_method == 'CARD-ONLY':
            checkout_data["payment_methods"] = ["CARD"]
        
        print(f'🔄 Creating IntaSend checkout: {checkout_data["api_ref"]}')
        
        # Call IntaSend API
        response = requests.post(
            'https://payment.intasend.com/api/v1/checkout/',
            json=checkout_data,
            headers={
                'Content-Type': 'application/json',
                'Accept': 'application/json'
            },
            timeout=30
        )
        
        print(f'📥 IntaSend response: {response.status_code}')
        
        if response.status_code not in [200, 201]:
            error_msg = response.json().get('detail', 'Failed to create checkout')
            print(f'❌ IntaSend error: {error_msg}')
            return jsonify({
                'success': False,
                'message': error_msg
            }), 400
        
        result = response.json()
        print(f'✅ Checkout created: {result.get("id")}')
        
        return jsonify({
            'success': True,
            'id': result['id'],
            'url': result['url'],
            'created_at': result.get('created_at')
        })
        
    except requests.exceptions.Timeout:
        print('❌ IntaSend timeout')
        return jsonify({
            'success': False,
            'message': 'Payment gateway timeout. Please try again.'
        }), 500
        
    except Exception as e:
        print(f'❌ Checkout error: {str(e)}')
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500


@app.route('/api/intasend/check-status', methods=['POST'])
def intasend_check_status():
    """Check IntaSend payment status"""
    try:
        data = request.get_json()
        checkout_id = data.get('checkout_id')
        
        if not checkout_id:
            return jsonify({
                'success': False,
                'state': 'PENDING'
            })
        
        public_key = 'ISPubKey_live_701b526c-5727-49e6-9b9e-da6f58c648e7'
        
        print(f'🔍 Checking status for: {checkout_id}')
        
        # Check status using query parameters
        response = requests.get(
            'https://payment.intasend.com/api/v1/checkout-status/',
            params={
                'public_key': public_key,
                'invoice_id': checkout_id
            },
            headers={
                'Content-Type': 'application/json',
                'Accept': 'application/json'
            },
            timeout=10
        )
        
        print(f'📥 Status response: {response.status_code}')
        
        # Handle 404 - checkout not found/expired
        if response.status_code == 404:
            print('⚠️ Checkout not found or expired')
            return jsonify({
                'success': False,
                'state': 'EXPIRED',
                'expired': True
            })
        
        if response.status_code != 200:
            print(f'⚠️ Non-200 response: {response.text}')
            return jsonify({
                'success': False,
                'state': 'EXPIRED',
                'expired': True
            })
        
        # Parse response
        result = response.json()
        state = result.get('state', 'PENDING').upper()
        
        print(f'✅ Current state: {state}')
        
        return jsonify({
            'success': True,
            'state': state,
            'id': result.get('id'),
            'expired': state == 'EXPIRED'
        })
            
    except requests.exceptions.Timeout:
        print('❌ Status check timeout')
        return jsonify({
            'success': False,
            'state': 'PENDING'
        })
        
    except Exception as e:
        print(f'❌ Status check error: {str(e)}')
        return jsonify({
            'success': False,
            'state': 'EXPIRED',
            'expired': True
        })


@app.route('/api/intasend/mpesa-stk', methods=['POST'])
def intasend_mpesa_stk():
    """Initiate M-Pesa STK Push via IntaSend - FIXED"""
    try:
        data = request.json
        
        # Validate required fields
        if not data.get('phone') or not data.get('amount'):
            return jsonify({
                'success': False,
                'message': 'Phone number and amount are required'
            }), 400
        
        # Prepare collection data for IntaSend
        collection_data = {
            "public_key": "ISPubKey_live_701b526c-5727-49e6-9b9e-da6f58c648e7",
            "amount": float(data['amount']),
            "phone_number": data['phone'],
            "email": data.get('email', 'customer@example.com'),
            "api_ref": data.get('invoice_number', f"PAY-{datetime.now().strftime('%Y%m%d%H%M%S')}"),
            "narrative": f"Payment for {data.get('customer_name', 'Customer')}"
        }
        
        print(f'📱 Initiating M-Pesa collection: {collection_data["api_ref"]}')
        
        # Call IntaSend Collection API (STK Push)
        response = requests.post(
            'https://payment.intasend.com/api/v1/send-money/initiate/',
            json=collection_data,
            headers={
                'Content-Type': 'application/json',
                'Accept': 'application/json'
            },
            timeout=30
        )
        
        print(f'📥 IntaSend M-Pesa response: {response.status_code}')
        
        if response.status_code not in [200, 201]:
            error_msg = response.json().get('detail', 'Failed to send M-Pesa STK')
            print(f'❌ M-Pesa error: {error_msg}')
            return jsonify({
                'success': False,
                'message': error_msg
            }), 400
        
        result = response.json()
        print(f'✅ M-Pesa STK sent: {result.get("id")}')
        
        return jsonify({
            'success': True,
            'checkout_id': result.get('id'),
            'tracking_id': result.get('tracking_id'),
            'message': 'STK Push sent successfully'
        })
        
    except requests.exceptions.Timeout:
        print('❌ M-Pesa timeout')
        return jsonify({
            'success': False,
            'message': 'M-Pesa request timeout. Please try again.'
        }), 500
        
    except Exception as e:
        print(f'❌ M-Pesa error: {str(e)}')
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500
    
    

    # Call IntaSend STK Push API
    # Return checkout_id for polling    

# ==================== PAYMENT VERIFICATION ENDPOINT ====================

@app.route('/api/payment/verify', methods=['POST'])
@login_required
def verify_payment():
    """Verify and finalize payment"""
    data = request.get_json()
    invoice_number = data.get('invoice_number')
    transaction_id = data.get('transaction_id')
    payment_method = data.get('payment_method')
    
    print(f'🔍 Verifying payment: {payment_method} - {transaction_id}')
    
    conn = sqlite3.connect('britech.db')
    c = conn.cursor()
    
    try:
        # Get invoice details
        c.execute('SELECT * FROM invoices WHERE invoice_number = ?', (invoice_number,))
        invoice = c.fetchone()
        
        if not invoice:
            conn.close()
            return jsonify({'success': False, 'message': 'Invoice not found'})
        
        # Check if already paid
        if invoice[8] == 'paid':
            conn.close()
            return jsonify({'success': False, 'message': 'Invoice already paid'})
        
        # Update invoice to paid
        c.execute('''UPDATE invoices 
                     SET status = "paid", payment_method = ?, transaction_id = ?, paid_at = ?
                     WHERE invoice_number = ?''',
                  (payment_method, transaction_id, datetime.now(), invoice_number))
        
        # Generate receipt
        receipt_number = f"RCP-{invoice[2]}-{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        c.execute('''INSERT INTO receipts 
                     (receipt_number, invoice_number, client_id, amount, currency, payment_method, transaction_id)
                     VALUES (?, ?, ?, ?, ?, ?, ?)''',
                  (receipt_number, invoice_number, invoice[2], invoice[6], invoice[7], 
                   payment_method, transaction_id))
        
        # Get client info for email
        c.execute('SELECT full_name, email FROM users WHERE client_id = ?', (invoice[2],))
        client = c.fetchone()
        
        conn.commit()
        conn.close()
        
        # Send confirmation emails
        if client:
            send_payment_confirmation_email(
                client[1], client[0], receipt_number, 
                invoice[6], invoice[7], payment_method
            )
            send_admin_payment_notification(
                client[0], receipt_number, invoice[6], invoice[7]
            )
        
        print(f'✅ Payment verified successfully: {receipt_number}')
        
        return jsonify({
            'success': True,
            'receipt_number': receipt_number,
            'message': 'Payment verified successfully'
        })
        
    except Exception as e:
        conn.close()
        print(f'❌ Verification error: {str(e)}')
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500
    

# # ==================== M-PESA CONFIGURATION ====================
# # Add these configuration variables at the top of your app
# MPESA_CONSUMER_KEY = 'yyBDB7h8jWLfBDDW7XoX0jmFmdqiB6u2PmAO9KuhqK6BGO9Q'
# MPESA_CONSUMER_SECRET = 'wRdgNn8IPGPYqiUS3GHdxwXFFXc9BpQA7G4tfcUiROfjgVf0TEOo0w79RSziRpbN'
# MPESA_BUSINESS_SHORTCODE = 'your_shortcode_here'
# MPESA_PASSKEY = 'your_passkey_here'
# MPESA_CALLBACK_URL = 'https://yourdomain.com/api/mpesa/callback'

# # M-Pesa API URLs
# MPESA_AUTH_URL = 'https://sandbox.safaricom.co.ke/oauth/v1/generate?grant_type=client_credentials'  # Use 'api.safaricom.co.ke' for production
# MPESA_STK_URL = 'https://sandbox.safaricom.co.ke/mpesa/stkpush/v1/processrequest'
# MPESA_QUERY_URL = 'https://sandbox.safaricom.co.ke/mpesa/stkpushquery/v1/query'

# def get_mpesa_access_token():
#     """Get M-Pesa OAuth access token"""
#     try:
#         auth_string = f"{MPESA_CONSUMER_KEY}:{MPESA_CONSUMER_SECRET}"
#         encoded_auth = base64.b64encode(auth_string.encode()).decode()
        
#         headers = {
#             'Authorization': f'Basic {encoded_auth}'
#         }
        
#         response = requests.get(MPESA_AUTH_URL, headers=headers)
#         result = response.json()
        
#         return result.get('access_token')
#     except Exception as e:
#         print(f"Error getting M-Pesa token: {e}")
#         return None

# # ==================== M-PESA BACKEND ENDPOINTS ====================
# @app.route('/api/mpesa/stk-push', methods=['POST'])
# @login_required
# def mpesa_stk_push():
#     """Initiate M-Pesa STK Push"""
#     try:
#         data = request.get_json()
        
#         phone = data.get('phone')
#         amount = int(float(data.get('amount', 0)))
#         reference = data.get('reference', 'Payment')
#         description = data.get('description', 'Payment')
        
#         if not phone or amount <= 0:
#             return jsonify({
#                 'success': False,
#                 'message': 'Invalid phone number or amount'
#             }), 400
        
#         # Get access token
#         access_token = get_mpesa_access_token()
#         if not access_token:
#             return jsonify({
#                 'success': False,
#                 'message': 'Failed to authenticate with M-Pesa'
#             }), 500
        
#         # Generate timestamp
#         timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
        
#         # Generate password
#         password_string = f"{MPESA_BUSINESS_SHORTCODE}{MPESA_PASSKEY}{timestamp}"
#         password = base64.b64encode(password_string.encode()).decode()
        
#         # Prepare request
#         headers = {
#             'Authorization': f'Bearer {access_token}',
#             'Content-Type': 'application/json'
#         }
        
#         payload = {
#             'BusinessShortCode': MPESA_BUSINESS_SHORTCODE,
#             'Password': password,
#             'Timestamp': timestamp,
#             'TransactionType': 'CustomerPayBillOnline',
#             'Amount': amount,
#             'PartyA': phone,
#             'PartyB': MPESA_BUSINESS_SHORTCODE,
#             'PhoneNumber': phone,
#             'CallBackURL': MPESA_CALLBACK_URL,
#             'AccountReference': reference,
#             'TransactionDesc': description
#         }
        
#         print(f"📱 Sending M-Pesa STK Push: {payload}")
        
#         response = requests.post(MPESA_STK_URL, json=payload, headers=headers, timeout=30)
#         result = response.json()
        
#         print(f"M-Pesa Response: {result}")
        
#         if result.get('ResponseCode') == '0':
#             return jsonify({
#                 'success': True,
#                 'CheckoutRequestID': result.get('CheckoutRequestID'),
#                 'MerchantRequestID': result.get('MerchantRequestID'),
#                 'ResponseDescription': result.get('ResponseDescription')
#             })
#         else:
#             return jsonify({
#                 'success': False,
#                 'message': result.get('ResponseDescription', 'M-Pesa request failed')
#             }), 400
            
#     except requests.exceptions.Timeout:
#         return jsonify({
#             'success': False,
#             'message': 'M-Pesa request timeout. Please try again.'
#         }), 500
        
#     except Exception as e:
#         print(f"M-Pesa error: {e}")
#         import traceback
#         traceback.print_exc()
#         return jsonify({
#             'success': False,
#             'message': str(e)
#         }), 500

# @app.route('/api/mpesa/query', methods=['POST'])
# @login_required
# def mpesa_query():
#     """Query M-Pesa transaction status"""
#     try:
#         data = request.get_json()
#         checkout_request_id = data.get('CheckoutRequestID')
        
#         if not checkout_request_id:
#             return jsonify({
#                 'success': False,
#                 'message': 'CheckoutRequestID is required'
#             }), 400
        
#         # Get access token
#         access_token = get_mpesa_access_token()
#         if not access_token:
#             return jsonify({
#                 'success': False,
#                 'message': 'Failed to authenticate with M-Pesa'
#             }), 500
        
#         # Generate timestamp
#         timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
        
#         # Generate password
#         password_string = f"{MPESA_BUSINESS_SHORTCODE}{MPESA_PASSKEY}{timestamp}"
#         password = base64.b64encode(password_string.encode()).decode()
        
#         # Prepare request
#         headers = {
#             'Authorization': f'Bearer {access_token}',
#             'Content-Type': 'application/json'
#         }
        
#         payload = {
#             'BusinessShortCode': MPESA_BUSINESS_SHORTCODE,
#             'Password': password,
#             'Timestamp': timestamp,
#             'CheckoutRequestID': checkout_request_id
#         }
        
#         response = requests.post(MPESA_QUERY_URL, json=payload, headers=headers, timeout=10)
#         result = response.json()
        
#         print(f"M-Pesa Query Response: {result}")
        
#         # Return standardized response
#         return jsonify({
#             'success': True,
#             'ResultCode': result.get('ResultCode'),
#             'ResultDesc': result.get('ResultDesc'),
#             'MpesaReceiptNumber': result.get('MpesaReceiptNumber')
#         })
        
#     except Exception as e:
#         print(f"M-Pesa query error: {e}")
#         return jsonify({
#             'success': False,
#             'ResultCode': '1',
#             'message': str(e)
#         }), 500

# @app.route('/api/mpesa/callback', methods=['POST'])
# def mpesa_callback():
#     """Handle M-Pesa callback"""
#     try:
#         data = request.get_json()
#         print(f"📥 M-Pesa Callback received: {data}")
        
#         # Process the callback
#         # Store transaction details in database
#         # Update invoice status
        
#         return jsonify({
#             'ResultCode': 0,
#             'ResultDesc': 'Success'
#         })
        
#     except Exception as e:
#         print(f"Callback error: {e}")
#         return jsonify({
#             'ResultCode': 1,
#             'ResultDesc': str(e)
#         }), 500



    
# ==================== RUN APPLICATION ====================
if __name__ == '__main__':
    init_db()
    create_admin_user()
    app.run(debug=True, port=5000)

