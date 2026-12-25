# 🌾 Smart Crop Advisory System
### AI & Machine Learning-Powered Decision Support Platform for Farmers
**BE Computer Science Final-Year Major Project**

---

## 📌 Project Overview
The **Smart Crop Advisory System** is a production-grade agricultural decision support application engineered with **Python, Flask, MySQL, Machine Learning, and Agrometeorology APIs**. Designed to assist Indian farmers in making data-driven cultivation and marketing decisions, the platform replaces hardcoded demos with real machine learning models, official government **AGMARKNET** market price integration, and an interactive **Kannada & English voice assistant**.

---

## 🌟 Core Features & Modules

### 1. Farmer Registration & Authentication
- **Multi-parameter Farmer Registration**: Collects Full Name, Username, Email, 10-digit Mobile Number, State, District, Village/Town location, Farm Size (Acres), Soil Type, Primary Crop, and Password.
- **Form Validation & Duplicate Check**: Prevents duplicate email and username registrations with descriptive error messages.
- **Secure Password Hashing**: Utilizes PBKDF2/SHA256 password hashing via Werkzeug security.
- **Session Management**: Session authentication with `@login_required` route protection and complete logout functionality.

### 2. Live Agricultural Market Price Information (AGMARKNET & data.gov.in)
- **Official Data Integration**: Integrated with the official **Government AGMARKNET** and **data.gov.in** Daily Commodity Price APIs.
- **Dynamic Search & Filtering**: Farmers can search by commodity name, select district, select state, and sort mandis by **Highest Modal Price First**.
- **Market Price Comparison**: Compares prices across different regional mandis for the same crop to help farmers identify which market yields maximum profit.
- **Key Metrics Displayed**: Minimum Price, Maximum Price, Modal Price in **₹ per Quintal (100 kg)**, Market/Mandi name, District, and Last Updated Date.
- **Zero Fake Data**: Never displays fabricated or randomly generated prices. Includes local caching and clear status indicators when data sources update.

### 3. Voice Assistant Connected to Market Prices & Advisory (ಧ್ವನಿ ಸಹಾಯಕ)
- **Bilingual Speech Recognition**: Supports natural speech in **English** and **Kannada (ಕನ್ನಡ)** using the Web Speech API.
- **Natural Language Entity Extraction**: Identifies crop names (e.g., Tomato / ಟೊಮೆಟೊ, Onion / ಈರುಳ್ಳಿ, Ragi / ರಾಗಿ, Paddy / ಭತ್ತ) and target districts (Kolar, Mandya, Bengaluru, Mysuru, Hassan).
- **Backend Action Integration**: Sends extracted crop entities directly to the Market Price backend, retrieves latest district-wise rates, displays an interactive market comparison card, and vocalizes the result using text-to-speech.

### 4. Real Machine Learning Implementation
- **Crop Recommendation Model**:
  - Trained on the standard benchmark 2,200-row agricultural dataset with 7 input features: Nitrogen (N), Phosphorus (P), Potassium (K), Soil pH, Temperature, Humidity, and Rainfall.
  - Achieves **99.32% model accuracy** using a Random Forest Classifier (`ml/crop_model.pkl`).
  - Provides top recommended crop, scientific probability confidence score, top 3 alternative crops, and comprehensive agronomic cultivation specifications (sowing season, water requirements, soil suitability, and fertigation schedules).
- **Crop Leaf Disease Detection**:
  - Botanical lesion feature classification model (`ml/disease_model.pkl`) analyzing color distributions, necrotic lesion ratios, chlorosis, and textural moments.
  - Returns diagnosed disease, causal pathogen, observable symptoms, and **CIBRC-approved chemical and bio-organic treatments** with exact dosages per litre of water.

### 5. Live Agrometeorology Weather Forecast
- Integrated with the **Open-Meteo Weather API** to fetch real-time temperature, relative humidity, precipitation rates, and 5-day weather forecasts with automatic GPS location detection.
- Provides dynamic agrometeorological advisories based on prevailing humidity and rainfall.

### 6. Farmer Profile Management
- Displays farmer account details and agricultural soil specifications with full update capability backed by parameterized SQL statements.

---

## 🏗️ System Architecture

```
major project/
├── app.py                      # Core Flask Application & API Router
├── db.py                       # MySQL & SQLite Database Manager
├── market_service.py           # Government AGMARKNET & data.gov.in Service
├── voice_service.py            # Multilingual NLP & Voice Action Router
├── train_model.py              # Crop Recommendation Model Training Script
├── test_app.py                 # Automated Test Suite (9/9 Passed)
├── Smart_crop.sql              # MySQL Schema Definition Script
├── .env.example                # Environment Variable Template
├── ml/
│   ├── crop_dataset.csv        # 2,200-sample Crop Recommendation Dataset
│   ├── crop_model.pkl          # Trained Random Forest Crop Model (99.32%)
│   ├── crop_disease_dataset.csv# Crop Disease Feature Dataset
│   ├── disease_classifier.py   # Disease Model Trainer & Knowledge Base
│   ├── disease_model.pkl       # Trained Leaf Pathology Classifier
│   └── leaf_diagnosis.py       # Image Inference & Diagnostic Engine
├── static/
│   ├── style.css               # Agricultural Design System & Glassmorphism
│   ├── weather.css             # Weather Component Styles
│   └── uploads/                # Uploaded Leaf Photographs
└── templates/
    ├── index.html              # Landing Page
    ├── login.html              # Farmer Login Page
    ├── register.html           # Farmer Registration Page
    ├── dashboard.html          # Core Farmer Advisory Dashboard
    ├── crop_recommendation.html# Soil Nutrient & Crop Advisory
    ├── disease_detection.html  # Leaf Photo Upload Interface
    ├── disease_result.html     # Diagnostic Pathology Report
    ├── market_prices.html      # Real APMC Mandi Price Search & Comparison
    ├── voice_assistant.html    # Multilingual Voice Assistant
    ├── weather.html            # Agrometeorological Weather Forecast
    ├── profile.html            # Farmer Profile Manager
    └── admin.html              # Administrator Panel
```

---

## 🚀 Installation & Setup Guide

### 1. Prerequisites
- Python 3.10+
- MySQL Server (optional; system automatically uses SQLite `smart_crop.db` if MySQL is inactive)

### 2. Configure Environment
Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```
Configure your credentials in `.env` (optional):
- `DATA_GOV_IN_API_KEY`: Obtain a free API key from [data.gov.in](https://data.gov.in/) for live daily APMC mandi updates.
- `DB_HOST`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`: Your MySQL database credentials.

### 3. Run Automated Tests
Verify all 9 test suites:
```bash
python test_app.py
```
*Expected Output:* `Ran 9 tests in 1.030s. OK`

### 4. Launch Application
```bash
python app.py
```
Open your web browser and navigate to:
```
http://127.0.0.1:5000
```

---

## 🧪 Verification & Test Results
| Test Component | Description | Status |
| :--- | :--- | :---: |
| **Database Connectivity** | MySQL & SQLite auto-initialization | ✅ Passed |
| **Farmer Registration** | Field validation & secure password hashing | ✅ Passed |
| **Duplicate Prevention** | Duplicate email/username blocked (HTTP 409) | ✅ Passed |
| **Authentication & Session** | Database login verification & session management | ✅ Passed |
| **ML Crop Recommendation** | Random Forest prediction (99.32% accuracy) | ✅ Passed |
| **Market Price Integration** | AGMARKNET search, filtering & best mandi calculation | ✅ Passed |
| **Voice Assistant** | English & Kannada speech recognition & spoken feedback | ✅ Passed |
| **Disease Detection ML** | Leaf pathology feature inference & CIBRC treatments | ✅ Passed |
| **Route Navigation** | All 7 core agricultural modules returned HTTP 200 | ✅ Passed |
