import os
import re
import time
from functools import wraps
from flask import Flask, render_template, request, redirect, jsonify, session, flash, url_for
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import joblib
import pandas as pd
import requests

import db
import market_service
import voice_service
import india_geography
from ml.leaf_diagnosis import predict_crop_disease

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "smart_crop_major_project_secret_key_vtu_2026")

ALLOWED_IMAGE_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_IMAGE_EXTENSIONS

# ---------------- LOGIN REQUIRED DECORATOR ----------------

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to access this page.", "warning")
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# ---------------- LOAD ML CROP MODEL ----------------

crop_model = None
try:
    crop_model_path = os.path.join(os.path.dirname(__file__), "ml", "crop_model.pkl")
    if os.path.exists(crop_model_path):
        crop_model = joblib.load(crop_model_path)
        print("[ML Model] Crop recommendation Random Forest model loaded successfully.")
    else:
        print("[ML Model Warning] Crop model file not found at", crop_model_path)
except Exception as e:
    print("[ML Model Load Error]:", e)

# ---------------- OPTIONAL GEMINI CONFIG ----------------

genai_model = None
GEMINI_KEY = os.environ.get("GEMINI_API_KEY", "")
if GEMINI_KEY and GEMINI_KEY != "YOUR_GEMINI_API_KEY":
    try:
        import google.generativeai as genai
        genai.configure(api_key=GEMINI_KEY)
        genai_model = genai.GenerativeModel("models/gemini-flash-lite-latest")
        print("[Gemini AI] Gemini API configured successfully.")
    except Exception as e:
        print("[Gemini AI Init Warning]:", e)

# ---------------- HOME ROUTE ----------------

@app.route('/')
def home():
    if "user_id" in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

# ---------------- AUTHENTICATION ROUTES ----------------

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'GET':
        if "user_id" in session:
            return redirect(url_for('dashboard'))
        return render_template('login.html')

    # POST Request - Process Login
    identifier = request.form.get('username', '').strip()
    password = request.form.get('password', '')

    if not identifier or not password:
        flash("Please enter both username/email and password.", "error")
        return render_template('login.html'), 400

    # Lookup user by username or email
    user = db.query_db(
        "SELECT * FROM users WHERE LOWER(username) = LOWER(%s) OR LOWER(email) = LOWER(%s)",
        (identifier, identifier),
        one=True
    )

    if not user:
        flash("Invalid username/email or password.", "error")
        return render_template('login.html'), 401

    # Check password (supports Werkzeug hash and existing plaintext without overwriting records)
    password_valid = False
    stored_hash = user.get('password', '')

    if stored_hash.startswith("scrypt:") or stored_hash.startswith("pbkdf2:"):
        password_valid = check_password_hash(stored_hash, password)
    else:
        password_valid = (stored_hash == password)
        if password_valid:
            try:
                # Upgrade legacy plain password to secure pbkdf2 hash in the database
                new_hash = generate_password_hash(password, method='pbkdf2:sha256')
                db.query_db("UPDATE users SET password = %s WHERE id = %s", (new_hash, user['id']), commit=True)
            except Exception:
                pass

    if not password_valid:
        flash("Invalid username/email or password.", "error")
        return render_template('login.html'), 401

    # Login successful: establish session
    session.clear()
    session['user_id'] = user['id']
    session['user_name'] = user.get('full_name') or user.get('name') or user.get('username') or 'Farmer'
    session['user_email'] = user.get('email', '')
    session['user_district'] = user.get('district', '')
    session['user_state'] = user.get('state', '')
    session['role'] = user.get('role', 'farmer')

    flash(f"Welcome back, {session['user_name']}!", "success")
    return redirect(url_for('dashboard'))

# ---------------- GEOGRAPHY APIS (28 STATES & 8 UTs) ----------------

@app.route('/api/states', methods=['GET'])
def api_states():
    """Returns official list of all 28 States and 8 Union Territories."""
    return jsonify(india_geography.get_all_states())

@app.route('/api/districts', methods=['GET'])
def api_districts():
    """Returns official list of districts for the given state name."""
    state = request.args.get('state', '').strip()
    districts = india_geography.get_districts(state)
    return jsonify({"state": state, "districts": districts, "total": len(districts)})

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'GET':
        if "user_id" in session:
            return redirect(url_for('dashboard'))
        return render_template('register.html')

    # POST Request - Process Farmer Registration
    # Accept both full_name/name, mobile_number/phone, village/location, farm_size/land_area, primary_crop/main_crop
    name = (request.form.get('full_name') or request.form.get('name') or '').strip()
    username = request.form.get('username', '').strip()
    email = request.form.get('email', '').strip().lower()
    phone = (request.form.get('mobile_number') or request.form.get('phone') or '').strip()
    state = request.form.get('state', '').strip()
    district = request.form.get('district', '').strip()
    village = (request.form.get('village') or request.form.get('location') or '').strip()
    farm_size = (request.form.get('farm_size') or request.form.get('land_area') or '').strip()
    soil_type = request.form.get('soil_type', '').strip()
    primary_crop = (request.form.get('primary_crop') or request.form.get('main_crop') or '').strip()
    password = request.form.get('password', '')
    confirm_password = request.form.get('confirm_password', '')

    # Comprehensive Form Validation
    if not name or len(name) < 2:
        flash("Please enter your full name (at least 2 characters).", "error")
        return render_template('register.html'), 400

    if not username or len(username) < 3:
        flash("Username must be at least 3 characters long.", "error")
        return render_template('register.html'), 400

    if not re.match(r'^[\w\.-]+@[\w\.-]+\.\w+$', email):
        flash("Please enter a valid email address.", "error")
        return render_template('register.html'), 400

    # Clean phone digits
    clean_phone = re.sub(r'\D', '', phone)
    if len(clean_phone) != 10:
        flash("Please enter a valid 10-digit mobile number.", "error")
        return render_template('register.html'), 400

    if not state or not district:
        flash("Please select your State and District.", "error")
        return render_template('register.html'), 400

    if len(password) < 6:
        flash("Password must be at least 6 characters long.", "error")
        return render_template('register.html'), 400

    if password != confirm_password:
        flash("Passwords do not match. Please re-enter carefully.", "error")
        return render_template('register.html'), 400

    # Prevent duplicate email registrations
    existing_email = db.query_db("SELECT id FROM users WHERE LOWER(email) = LOWER(%s)", (email,), one=True)
    if existing_email:
        flash("An account with this email address already exists. Please log in.", "error")
        return render_template('register.html'), 409

    # Prevent duplicate username registrations
    existing_username = db.query_db("SELECT id FROM users WHERE LOWER(username) = LOWER(%s)", (username,), one=True)
    if existing_username:
        flash("This username is already taken. Please choose another username.", "error")
        return render_template('register.html'), 409

    # Hash password securely using PBKDF2/SHA256
    hashed_password = generate_password_hash(password, method='pbkdf2:sha256')

    # Truncate string inputs to comply with schema VARCHAR maximum lengths
    clean_name = name[:100]
    clean_username = username[:50]
    clean_email = email[:255]
    clean_phone = clean_phone[:20]
    clean_state = state[:100]
    clean_district = district[:100]
    clean_village = village[:150]
    clean_farm_size = farm_size[:50]
    clean_soil_type = soil_type[:50]
    clean_primary_crop = primary_crop[:100]
    clean_location = f"{village}, {district}, {state}" if village else f"{district}, {state}"

    # Store registration information in MySQL / SQLite database
    try:
        # Dynamically detect table columns to support both original, transitional, and fully migrated schemas
        users_cols = db.get_table_columns("users")

        insert_dict = {
            'username': clean_username,
            'email': clean_email,
            'password': hashed_password,
            'state': clean_state,
            'district': clean_district,
        }

        # Dynamically map existing columns
        if 'full_name' in users_cols:
            insert_dict['full_name'] = clean_name
        if 'name' in users_cols:
            insert_dict['name'] = clean_name
        if 'mobile_number' in users_cols:
            insert_dict['mobile_number'] = clean_phone
        if 'phone' in users_cols:
            insert_dict['phone'] = clean_phone
        if 'village' in users_cols:
            insert_dict['village'] = clean_village
        if 'location' in users_cols:
            insert_dict['location'] = clean_location[:150]
        if 'farm_size' in users_cols:
            insert_dict['farm_size'] = clean_farm_size
        if 'land_area' in users_cols:
            insert_dict['land_area'] = clean_farm_size
        if 'soil_type' in users_cols:
            insert_dict['soil_type'] = clean_soil_type
        if 'primary_crop' in users_cols:
            insert_dict['primary_crop'] = clean_primary_crop
        if 'main_crop' in users_cols:
            insert_dict['main_crop'] = clean_primary_crop
        if 'role' in users_cols:
            insert_dict['role'] = 'farmer'

        col_keys = [c for c in insert_dict.keys() if c in users_cols]
        if not col_keys:
            col_keys = ['username', 'email', 'password']

        placeholders = ["%s"] * len(col_keys)
        vals = tuple(insert_dict[k] for k in col_keys)
        sql = f"INSERT INTO users ({', '.join(col_keys)}) VALUES ({', '.join(placeholders)})"

        db.query_db(sql, vals, commit=True)

        flash("Registration successful! You can now log in with your credentials.", "success")
        return redirect(url_for('login'))

    except Exception as e:
        import traceback
        conn, engine = db.get_connection()
        try:
            conn.close()
        except Exception:
            pass

        print("\n" + "=" * 65)
        print("[FARMER REGISTRATION ERROR - SECURE SERVER DIAGNOSTIC]")
        print("=" * 65)
        print(f"Active Engine: {engine.upper()}")
        print(f"Configured Host: {db.DB_HOST}:{db.DB_PORT}, Database: {db.DB_NAME}, User: {db.DB_USER}")
        last_err = db.get_last_mysql_error()
        if last_err:
            print(f"MySQL Diagnostic Notice: {last_err}")
        print(f"Exception Type: {type(e).__name__}")
        print(f"Exception Message: {str(e)}")
        print(f"Detected 'users' table columns: {db.get_table_columns('users')}")
        traceback.print_exc()
        print("=" * 65 + "\n")

        # Display descriptive flash error message without leaking sensitive passwords
        err_str = str(e).lower()
        if "duplicate" in err_str or "unique" in err_str or "1062" in err_str:
            flash("An account with this email address or username already exists. Please log in.", "error")
        elif "2003" in err_str or "can't connect" in err_str or "10060" in err_str:
            flash("Database Error: Could not connect to MySQL Server on localhost:3306. Please ensure MySQL97 service is started.", "error")
        elif "access denied" in err_str or "1045" in err_str:
            flash("Database Error: Access denied for MySQL user. Please verify DB_PASSWORD in configuration.", "error")
        else:
            clean_msg = str(e).split("]")[-1].strip()[:100]
            flash(f"Registration failed due to a database error ({clean_msg}). Please try again.", "error")

        return render_template('register.html'), 500

@app.route('/logout')
def logout():
    session.clear()
    flash("You have been logged out successfully.", "info")
    return redirect(url_for('login'))

# ---------------- DASHBOARD ROUTE ----------------

@app.route('/dashboard')
@login_required
def dashboard():
    user = db.query_db("SELECT * FROM users WHERE id = %s", (session['user_id'],), one=True)
    return render_template('dashboard.html', user=user)

# ---------------- FARMER PROFILE ----------------

@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    user_id = session['user_id']

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        phone = request.form.get('phone', '').strip()
        state = request.form.get('state', '').strip()
        district = request.form.get('district', '').strip()
        location = request.form.get('location', '').strip()
        land_area = request.form.get('land_area', '').strip()
        soil_type = request.form.get('soil_type', '').strip()
        main_crop = request.form.get('main_crop', '').strip()

        if not name or not phone:
            flash("Name and Phone number are required.", "error")
        else:
            clean_phone = re.sub(r'\D', '', phone)
            full_loc = f"{location}, {district}, {state}" if location else f"{district}, {state}"
            users_cols = db.get_table_columns("users")
            update_map = {}
            if 'full_name' in users_cols:
                update_map['full_name'] = name
            if 'name' in users_cols:
                update_map['name'] = name
            if 'mobile_number' in users_cols:
                update_map['mobile_number'] = clean_phone
            if 'phone' in users_cols:
                update_map['phone'] = clean_phone
            if 'state' in users_cols:
                update_map['state'] = state
            if 'district' in users_cols:
                update_map['district'] = district
            if 'village' in users_cols:
                update_map['village'] = location
            if 'location' in users_cols:
                update_map['location'] = full_loc
            if 'farm_size' in users_cols:
                update_map['farm_size'] = land_area
            if 'land_area' in users_cols:
                update_map['land_area'] = land_area
            if 'soil_type' in users_cols:
                update_map['soil_type'] = soil_type
            if 'primary_crop' in users_cols:
                update_map['primary_crop'] = main_crop
            if 'main_crop' in users_cols:
                update_map['main_crop'] = main_crop

            if update_map:
                set_clause = ", ".join([f"{c} = %s" for c in update_map.keys()])
                vals = list(update_map.values()) + [user_id]
                db.query_db(f"UPDATE users SET {set_clause} WHERE id = %s", tuple(vals), commit=True)

            session['user_name'] = name
            session['user_district'] = district
            session['user_state'] = state
            flash("Profile updated successfully!", "success")

    user = db.query_db("SELECT * FROM users WHERE id = %s", (user_id,), one=True)
    return render_template('profile.html', user=user)

# ---------------- CROP RECOMMENDATION ----------------

CROP_AGRONOMIC_GUIDE = {
    "rice": {"season": "Kharif (June - Nov)", "water": "High (1200 - 1500 mm)", "soil": "Clayey Loam / Alluvial", "duration": "120 - 150 Days", "fertilizer": "NPK 100:50:50 kg/ha"},
    "maize": {"season": "Kharif / Rabi", "water": "Moderate (500 - 750 mm)", "soil": "Well-drained Sandy Loam", "duration": "90 - 110 Days", "fertilizer": "NPK 120:60:40 kg/ha"},
    "chickpea": {"season": "Rabi (Oct - March)", "water": "Low (350 - 450 mm)", "soil": "Sandy Loam to Clay Loam", "duration": "95 - 115 Days", "fertilizer": "NPK 20:50:20 kg/ha + Rhizobium"},
    "kidneybeans": {"season": "Rabi / Spring", "water": "Moderate (400 - 500 mm)", "soil": "Rich Loam pH 6.0-7.0", "duration": "90 - 120 Days", "fertilizer": "NPK 30:60:40 kg/ha"},
    "pigeonpeas": {"season": "Kharif (June - Jan)", "water": "Moderate (600 - 700 mm)", "soil": "Deep Black / Loam Soil", "duration": "160 - 200 Days", "fertilizer": "NPK 25:50:25 kg/ha"},
    "mothbeans": {"season": "Kharif (Drought Tolerant)", "water": "Low (200 - 350 mm)", "soil": "Sandy / Light Sandy Loam", "duration": "75 - 90 Days", "fertilizer": "NPK 15:40:0 kg/ha"},
    "mungbean": {"season": "Kharif / Summer", "water": "Low to Moderate (350 - 450 mm)", "soil": "Well-drained Loam", "duration": "65 - 75 Days", "fertilizer": "NPK 20:40:20 kg/ha"},
    "blackgram": {"season": "Kharif / Rabi", "water": "Moderate (400 - 500 mm)", "soil": "Heavier Loam / Black Soil", "duration": "70 - 85 Days", "fertilizer": "NPK 20:40:20 kg/ha"},
    "lentil": {"season": "Rabi (Nov - April)", "water": "Low (300 - 400 mm)", "soil": "Light Loam / Alluvial", "duration": "110 - 130 Days", "fertilizer": "NPK 20:40:20 kg/ha"},
    "pomegranate": {"season": "Year-round (Ambe/Mrig Bahar)", "water": "Moderate Drip", "soil": "Deep Loamy pH 6.5-7.5", "duration": "Perennial Orchard", "fertilizer": "NPK 250:125:125 g/tree/year"},
    "banana": {"season": "Year-round (Humid Tropics)", "water": "High (1800 - 2000 mm)", "soil": "Deep Fertile Alluvial Loam", "duration": "11 - 14 Months", "fertilizer": "NPK 200:50:200 g/plant"},
    "mango": {"season": "Flowering in Winter, Harvest Summer", "water": "Moderate", "soil": "Deep Alluvial Loam pH 5.5-7.5", "duration": "Perennial Orchard", "fertilizer": "NPK 500:250:500 g/tree/year"},
    "grapes": {"season": "Pruning Oct/April", "water": "Controlled Drip", "soil": "Sandy Loam pH 6.5-7.5", "duration": "Perennial Vineyard", "fertilizer": "NPK 100:60:120 kg/ha"},
    "watermelon": {"season": "Zaid / Summer (Jan - May)", "water": "Moderate (400 - 600 mm)", "soil": "Sandy Riverbeds / Rich Loam", "duration": "80 - 100 Days", "fertilizer": "NPK 80:40:60 kg/ha"},
    "muskmelon": {"season": "Summer (Feb - June)", "water": "Moderate Drip", "soil": "Well-drained Sandy Loam", "duration": "75 - 90 Days", "fertilizer": "NPK 80:40:40 kg/ha"},
    "apple": {"season": "Temperate Winter Chilling", "water": "Moderate (1000 - 1200 mm)", "soil": "Deep Well-drained Loam", "duration": "Perennial Orchard", "fertilizer": "NPK 350:175:350 g/tree"},
    "orange": {"season": "Subtropical / Tropical", "water": "Moderate (800 - 1100 mm)", "soil": "Well-drained Loam pH 6.0-7.0", "duration": "Perennial Orchard", "fertilizer": "NPK 300:150:200 g/tree"},
    "papaya": {"season": "Year-round (Warm Humid)", "water": "Regular Drip", "soil": "Rich Sandy Loam pH 6.0-6.8", "duration": "10 - 12 Months", "fertilizer": "NPK 200:200:250 g/plant/year"},
    "coconut": {"season": "Coastal / Humid Tropics", "water": "High (1500 - 2000 mm)", "soil": "Coastal Sands / Red Loam", "duration": "Perennial Palm", "fertilizer": "NPK 500:320:1200 g/palm/year"},
    "cotton": {"season": "Kharif (May - Dec)", "water": "Moderate (700 - 1000 mm)", "soil": "Deep Black Cotton Soil (Vertisol)", "duration": "150 - 180 Days", "fertilizer": "NPK 120:60:60 kg/ha"},
    "jute": {"season": "Pre-Kharif / Monsoon", "water": "High (1500 mm+)", "soil": "New Alluvial Silt Loam", "duration": "120 - 140 Days", "fertilizer": "NPK 60:30:30 kg/ha"},
    "coffee": {"season": "Hilly Mist / Plantation", "water": "High (1500 - 2200 mm)", "soil": "Rich Humus Jungle Loam pH 6.0", "duration": "Perennial Plantation", "fertilizer": "NPK 140:90:140 kg/ha"}
}

@app.route('/crop_recommendation')
@login_required
def crop_recommendation():
    return render_template('crop_recommendation.html')

@app.route('/get_crop_recommendation', methods=['POST'])
@login_required
def get_crop_recommendation():
    try:
        data = request.get_json() if request.is_json else request.form.to_dict()
        data = data or {}

        N = float(data.get('N', 90))
        P = float(data.get('P', 42))
        K = float(data.get('K', 43))
        ph = float(data.get('ph', 6.5))
        temperature = float(data.get('temperature', 25.0))
        humidity = float(data.get('humidity', 70.0))
        rainfall = float(data.get('rainfall', 100.0))

        # Check if latitude and longitude were passed to optionally auto-enrich weather
        latitude = data.get('latitude')
        longitude = data.get('longitude')
        if latitude and longitude and 'temperature' not in data:
            try:
                url = f"https://api.open-meteo.com/v1/forecast?latitude={latitude}&longitude={longitude}&current=temperature_2m,relative_humidity_2m,precipitation"
                w_resp = requests.get(url, timeout=3.5).json()
                temperature = w_resp["current"]["temperature_2m"]
                humidity = w_resp["current"]["relative_humidity_2m"]
                rainfall = w_resp["current"]["precipitation"]
            except Exception:
                pass

        crop = "rice"
        confidence = 95.0
        top_alternatives = []

        if crop_model:
            input_df = pd.DataFrame(
                [[N, P, K, temperature, humidity, ph, rainfall]],
                columns=['N', 'P', 'K', 'temperature', 'humidity', 'ph', 'rainfall']
            )
            prediction = crop_model.predict(input_df)
            crop = str(prediction[0]).lower()

            # Scientific probabilities
            try:
                probas = crop_model.predict_proba(input_df)[0]
                classes = list(crop_model.classes_)
                ranked_indices = probas.argsort()[::-1]
                top_idx = ranked_indices[0]
                confidence = round(float(probas[top_idx]) * 100, 1)

                for idx in ranked_indices[1:4]:
                    if probas[idx] > 0.01:
                        top_alternatives.append({
                            "crop": classes[idx].capitalize(),
                            "probability": round(float(probas[idx]) * 100, 1)
                        })
            except Exception as _e:
                print("[Predict Proba Warning]:", _e)

        # Agronomic guide details
        guide = CROP_AGRONOMIC_GUIDE.get(crop, {
            "season": "Kharif / Rabi",
            "water": "Moderate",
            "soil": "Fertile Loam",
            "duration": "90 - 120 Days",
            "fertilizer": "NPK Balanced Fertigation"
        })

        # Save to database crop_recommendations log
        try:
            db.query_db("""
                INSERT INTO crop_recommendations
                (user_id, nitrogen, phosphorus, potassium, temperature, humidity, ph, rainfall, recommended_crop)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (session['user_id'], N, P, K, temperature, humidity, ph, rainfall, crop.capitalize()), commit=True)
        except Exception as e:
            print("[Crop Rec Log Warning]:", e)

        return jsonify({
            "success": True,
            "crop": crop.capitalize(),
            "confidence": confidence,
            "temperature": round(temperature, 1),
            "humidity": round(humidity, 1),
            "rainfall": round(rainfall, 1),
            "top_alternatives": top_alternatives,
            "agronomic_guide": guide
        })

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 400

# ---------------- CROP DISEASE DETECTION ----------------

@app.route('/disease_detection')
@login_required
def disease_detection():
    return render_template('disease_detection.html')

@app.route('/predict_disease', methods=['POST'])
@login_required
def predict_disease():
    if 'image' not in request.files:
        flash("Please upload a leaf photograph.", "error")
        return redirect(url_for('disease_detection'))

    file = request.files['image']
    if file.filename == '':
        flash("No file selected. Please select a leaf image.", "error")
        return redirect(url_for('disease_detection'))

    if file and allowed_file(file.filename):
        uploads_dir = os.path.join(app.root_path, 'static', 'uploads')
        os.makedirs(uploads_dir, exist_ok=True)
        safe_name = f"{session.get('user_id', 1)}_{int(time.time())}_{secure_filename(file.filename)}"
        file_path = os.path.join(uploads_dir, safe_name)
        file.save(file_path)

        # Real ML leaf disease model inference
        diagnosis = predict_crop_disease(file_path, filename=file.filename)

        # Log to disease_history in MySQL / SQLite database
        try:
            db.query_db("""
                INSERT INTO disease_history (user_id, image_path, disease_name, remedy, confidence)
                VALUES (%s, %s, %s, %s, %s)
            """, (session['user_id'], safe_name, diagnosis['disease_name'], diagnosis['chemical_control'], diagnosis['confidence'] / 100.0), commit=True)
        except Exception as e:
            print("[Disease Log Warning]:", e)

        return render_template(
            'disease_result.html',
            diagnosis=diagnosis,
            image_filename=safe_name
        )

    flash("Invalid image format. Supported formats: JPG, JPEG, PNG, WEBP.", "error")
    return redirect(url_for('disease_detection'))

# ---------------- MARKET PRICES (REAL DATA INTEGRATION) ----------------

@app.route('/market_prices')
@login_required
def market_prices():
    commodity = request.args.get('commodity', '').strip()
    state = request.args.get('state', '').strip()
    district = request.args.get('district', '').strip()
    sort_by = request.args.get('sort_by', 'modal_desc').strip()

    # If no search filters provided, default to popular staples in farmer's state/district
    search_comm = commodity
    search_dist = district
    search_state = state

    results = market_service.search_market_prices(
        commodity=search_comm,
        state=search_state,
        district=search_dist,
        sort_by=sort_by
    )

    filter_options = market_service.get_available_filters()

    return render_template(
        'market_prices.html',
        results=results,
        query_commodity=commodity,
        query_state=state,
        query_district=district,
        query_sort=sort_by,
        filter_options=filter_options
    )

@app.route('/api/market_prices', methods=['GET'])
@login_required
def api_market_prices():
    commodity = request.args.get('commodity', '').strip()
    state = request.args.get('state', '').strip()
    district = request.args.get('district', '').strip()
    sort_by = request.args.get('sort_by', 'modal_desc').strip()

    results = market_service.search_market_prices(
        commodity=commodity,
        state=state,
        district=district,
        sort_by=sort_by
    )
    return jsonify(results)

# ---------------- VOICE ASSISTANT ----------------

@app.route('/voice_assistant')
@login_required
def voice_assistant():
    return render_template('voice_assistant.html')

@app.route('/ask_ai', methods=['POST'])
@app.route('/api/voice_assistant', methods=['POST'])
@login_required
def ask_ai():
    try:
        data = request.get_json() or {}
        question = data.get('question', '').strip()
        language = data.get('language', 'en-IN')
        module = data.get('module', None)
        context = data.get('context', {})

        if not question:
            return jsonify({"answer": "Please ask a farming or market price question."})

        # Enrich context with logged-in user profile details if available
        if 'user_id' in session and isinstance(context, dict):
            if not context.get('user_district') and session.get('user_district'):
                context['user_district'] = session.get('user_district')
            if not context.get('user_state') and session.get('user_state'):
                context['user_state'] = session.get('user_state')
            try:
                user = db.query_db("SELECT district, state, soil_type, primary_crop FROM users WHERE id = %s", (session['user_id'],), one=True)
                if user:
                    if not context.get('user_district'):
                        context['user_district'] = user.get('district')
                    if not context.get('user_state'):
                        context['user_state'] = user.get('state')
                    if not context.get('user_soil'):
                        context['user_soil'] = user.get('soil_type')
                    if not context.get('user_crop'):
                        context['user_crop'] = user.get('primary_crop')
            except Exception:
                pass

        # Process voice query with NLP action router
        response = voice_service.process_voice_query(question, language=language, current_module=module, context=context)
        return jsonify(response)

    except Exception as e:
        print("[Voice AI Error]:", e)
        return jsonify({
            "answer": "Unable to process the query right now. Please try again.",
            "error": str(e)
        })

# ---------------- WEATHER FORECAST ----------------

@app.route('/weather')
@login_required
def weather():
    lat = request.args.get('lat', 12.9716)
    lon = request.args.get('lon', 77.5946)

    temperature = 26.5
    humidity = 68.0
    rainfall = 2.4
    forecast = [
        {"date": "Day 1", "max": 28, "min": 20, "rain": 10},
        {"date": "Day 2", "max": 29, "min": 21, "rain": 25},
        {"date": "Day 3", "max": 27, "min": 19, "rain": 60},
        {"date": "Day 4", "max": 26, "min": 19, "rain": 75},
        {"date": "Day 5", "max": 28, "min": 20, "rain": 30}
    ]

    try:
        url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current=temperature_2m,relative_humidity_2m,precipitation,weather_code&daily=temperature_2m_max,temperature_2m_min,precipitation_probability_max&forecast_days=5&timezone=auto"
        weather_res = requests.get(url, timeout=3.5).json()
        daily = weather_res.get("daily", {})
        if "time" in daily:
            forecast = []
            for i in range(len(daily["time"])):
                forecast.append({
                    "date": daily["time"][i],
                    "max": daily["temperature_2m_max"][i],
                    "min": daily["temperature_2m_min"][i],
                    "rain": daily["precipitation_probability_max"][i]
                })
        temperature = weather_res.get("current", {}).get("temperature_2m", temperature)
        humidity = weather_res.get("current", {}).get("relative_humidity_2m", humidity)
        rainfall = weather_res.get("current", {}).get("precipitation", rainfall)
    except Exception:
        pass

    if rainfall > 15 and humidity > 70:
        suggestion = "🌾 Recommended Crop: Paddy (Rice) - High moisture and rainfall suitable for paddy transplantation."
    elif temperature > 28:
        suggestion = "🌽 Recommended Crop: Maize / Millets - Drought-tolerant crops suitable for higher temperatures."
    elif temperature < 22:
        suggestion = "🌱 Recommended Crop: Wheat / Mustard - Cool temperatures favor rabi crop germination."
    else:
        suggestion = "🥜 Recommended Crop: Groundnut / Pulses - Moderate temperatures ideal for legume cultivation."

    return render_template(
        'weather.html',
        temperature=temperature,
        humidity=humidity,
        rainfall=rainfall,
        forecast=forecast,
        suggestion=suggestion
    )

# ---------------- ADMIN DASHBOARD ----------------

@app.route('/admin')
@login_required
def admin():
    try:
        user = db.query_db("SELECT * FROM users WHERE id = %s", (session['user_id'],), one=True)
    except Exception:
        user = None

    if not user or (user.get('role') != 'admin' and user.get('username') != 'admin'):
        flash("Access Denied: Administrator privileges required.", "error")
        return redirect(url_for('dashboard'))

    try:
        users_list = db.query_db("SELECT id, name, username, email, phone, location, role, created_at FROM users") or []
    except Exception:
        users_list = []

    conn, engine = db.get_connection()
    try:
        conn.close()
    except Exception:
        pass

    return render_template(
        'admin.html',
        users=users_list,
        total_users=len(users_list),
        db_engine=engine
    )

# ---------------- RUN APP ----------------

if __name__ == '__main__':
    app.run(debug=True)
