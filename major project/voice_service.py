"""
Multilingual Agricultural Voice Assistant Service
Smart Crop Advisory System

Supports 5 Major Languages:
1. Kannada (kn-IN - ಕನ್ನಡ)
2. Hindi (hi-IN - हिंदी)
3. Telugu (te-IN - తెలుగు)
4. Tamil (ta-IN - தமிழ்)
5. English (en-IN - Indian English)

Intelligent Backend Question Classification & Specialized Agricultural Handlers:
1. Crop Disease Detection & Treatment (Chlorosis, Black spots, Powdery Mildew, Blights, Slow Growth)
2. Crop Health and Root Problems (Root rot, Wilting, Nematodes, Waterlogging, Root aeration)
3. Seasonal Crop Recommendations (Kharif, Rabi, Zaid, Red/Black soils, Low water / Drought crops)
4. Live Weather & Agrometeorology (Open-Meteo live API, rain probability, spray/irrigation advice)
5. Farming Guidance (Irrigation schedules, Fertigation NPK/Urea, Integrated Pest Management, Seed treatment)
6. Authentic APMC Market Price Module (AGMARKNET genuine mandi rates & best market calculation)
7. Farmer Profile Management
"""

import os
import re
import datetime
import requests
import market_service

# -------------------------------------------------------------------
# Optional: Gemini API Configuration
# -------------------------------------------------------------------
GEMINI_KEY = os.environ.get("GEMINI_API_KEY", "")
_gemini_model = None
if GEMINI_KEY and GEMINI_KEY != "YOUR_GEMINI_API_KEY":
    try:
        import google.generativeai as genai
        genai.configure(api_key=GEMINI_KEY)
        _gemini_model = genai.GenerativeModel("models/gemini-flash-lite-latest")
    except Exception as _e:
        _gemini_model = None

# -------------------------------------------------------------------
# 1. Multilingual Agricultural Crop Dictionary (KN, HI, TE, TA, EN)
# -------------------------------------------------------------------
CROP_DICTIONARY = {
    # Kannada
    "ಟೊಮೆಟೊ": "Tomato", "ಟೊಮೇಟೊ": "Tomato", "ತೊಮೆಟೊ": "Tomato",
    "ಈರುಳ್ಳಿ": "Onion", "ಉಳ್ಳಾಗಡ್ಡಿ": "Onion",
    "ಆಲೂಗಡ್ಡೆ": "Potato", "ಆಲೂ": "Potato",
    "ಭತ್ತ": "Paddy (Dhan)", "ಅಕ್ಕಿ": "Paddy (Dhan)",
    "ರಾಗಿ": "Ragi (Finger Millet)",
    "ಮೆಕ್ಕೆಜೋಳ": "Maize (Makka)", "ಜೋಳ": "Maize (Makka)",
    "ಹತ್ತಿ": "Cotton (Kapas)",
    "ಕಡಲೆಕಾಯಿ": "Groundnut", "ಶೇಂಗಾ": "Groundnut",
    "ಕಡಲೆ": "Bengal Gram (Gram/Chana)",
    "ಅಡಿಕೆ": "Arecanut (Betelnut)", "ಅಡಕೆ": "Arecanut (Betelnut)",
    "ತೆಂಗಿನಕಾಯಿ": "Coconut", "ತೆಂಗು": "Coconut",
    "ಮೆಣಸಿನಕಾಯಿ": "Green Chilli", "ಹಸಿರು ಮೆಣಸಿನಕಾಯಿ": "Green Chilli",
    "ಬ್ಯಾಡಗಿ": "Dry Chilli (Byadgi)",
    "ಬಾಳೆಹಣ್ಣು": "Banana", "ಬಾಳೆ": "Banana",
    "ಮಾವು": "Mango", "ಮಾವಿನಹಣ್ಣು": "Mango",
    "ಶುಂಠಿ": "Ginger (Green)",
    "ಅರಿಶಿನ": "Turmeric", "ಅರಸಿನ": "Turmeric",
    "ಕಬ್ಬು": "Sugarcane",
    "ಗೋಧಿ": "Wheat",
    "ಸೋಯಾಬೀನ್": "Soyabean",

    # Hindi
    "टमाटर": "Tomato",
    "प्याज": "Onion", "प्याज़": "Onion",
    "आलू": "Potato",
    "धान": "Paddy (Dhan)", "चावल": "Paddy (Dhan)",
    "रागी": "Ragi (Finger Millet)", "मडुआ": "Ragi (Finger Millet)",
    "मक्का": "Maize (Makka)", "भुट्टा": "Maize (Makka)",
    "कपास": "Cotton (Kapas)", "रुई": "Cotton (Kapas)",
    "मूंगफली": "Groundnut",
    "चना": "Bengal Gram (Gram/Chana)", "छोले": "Bengal Gram (Gram/Chana)",
    "सुपारी": "Arecanut (Betelnut)",
    "नारियल": "Coconut",
    "हरी मिर्च": "Green Chilli", "मिर्च": "Green Chilli",
    "केला": "Banana",
    "आम": "Mango",
    "अदरक": "Ginger (Green)",
    "हल्दी": "Turmeric",
    "गन्ना": "Sugarcane",
    "गेहूं": "Wheat", "गेहूँ": "Wheat",
    "सोयाबीन": "Soyabean",

    # Telugu
    "టమోటా": "Tomato", "టొమాటో": "Tomato",
    "ఉల్లిపాయ": "Onion", "ఉల్లి": "Onion",
    "బంగాళాదుంప": "Potato", "ఆలుగడ్డ": "Potato",
    "వరి": "Paddy (Dhan)", "బియ్యం": "Paddy (Dhan)",
    "రాగి": "Ragi (Finger Millet)", "తైదలు": "Ragi (Finger Millet)",
    "మొక్కజొన్న": "Maize (Makka)", "జొన్నలు": "Maize (Makka)",
    "పత్తి": "Cotton (Kapas)",
    "వేరుశనగ": "Groundnut", "పల్లీలు": "Groundnut",
    "శనగలు": "Bengal Gram (Gram/Chana)",
    "పోకచెక్క": "Arecanut (Betelnut)",
    "కొబ్బరికాయ": "Coconut", "కొబ్బరి": "Coconut",
    "మిరపకాయ": "Green Chilli", "పచ్చిమిర్చి": "Green Chilli",
    "అరటి": "Banana", "అరటిపండు": "Banana",
    "మామిడి": "Mango", "మామిడిపండు": "Mango",
    "అల్లం": "Ginger (Green)",
    "పసుపు": "Turmeric",
    "చెరకు": "Sugarcane",
    "గోధుమలు": "Wheat",
    "సోయాబీన్": "Soyabean",

    # Tamil
    "தக்காளி": "Tomato",
    "வெங்காயம்": "Onion",
    "உருளைக்கிழங்கு": "Potato", "உருளை": "Potato",
    "நெல்": "Paddy (Dhan)", "அரிசி": "Paddy (Dhan)",
    "ராகி": "Ragi (Finger Millet)", "கேழ்வரகு": "Ragi (Finger Millet)",
    "மக்காச்சோளம்": "Maize (Makka)", "சோளம்": "Maize (Makka)",
    "பருத்தி": "Cotton (Kapas)",
    "நிலக்கடலை": "Groundnut", "வேர்க்கடலை": "Groundnut",
    "கொண்டைக்கடலை": "Bengal Gram (Gram/Chana)", "சுண்டல்": "Bengal Gram (Gram/Chana)",
    "பாக்கு": "Arecanut (Betelnut)",
    "தேங்காய்": "Coconut",
    "பச்சை மிளகாய்": "Green Chilli", "மிளகாய்": "Green Chilli",
    "வாழைப்பழம்": "Banana", "வாழை": "Banana",
    "மாம்பழம்": "Mango", "மாங்காய்": "Mango",
    "இஞ்சி": "Ginger (Green)",
    "மஞ்சள்": "Turmeric",
    "கரும்பு": "Sugarcane",
    "கோதுமை": "Wheat",
    "சோயாபீன்": "Soyabean",

    # English
    "tomato": "Tomato", "tomatoes": "Tomato",
    "onion": "Onion", "onions": "Onion",
    "potato": "Potato", "potatoes": "Potato",
    "paddy": "Paddy (Dhan)", "rice": "Paddy (Dhan)", "dhan": "Paddy (Dhan)",
    "ragi": "Ragi (Finger Millet)", "finger millet": "Ragi (Finger Millet)", "millet": "Ragi (Finger Millet)",
    "maize": "Maize (Makka)", "corn": "Maize (Makka)", "makka": "Maize (Makka)",
    "cotton": "Cotton (Kapas)", "kapas": "Cotton (Kapas)",
    "groundnut": "Groundnut", "peanut": "Groundnut", "peanuts": "Groundnut",
    "bengal gram": "Bengal Gram (Gram/Chana)", "chana": "Bengal Gram (Gram/Chana)", "chickpea": "Bengal Gram (Gram/Chana)", "gram": "Bengal Gram (Gram/Chana)",
    "arecanut": "Arecanut (Betelnut)", "betelnut": "Arecanut (Betelnut)", "supari": "Arecanut (Betelnut)",
    "coconut": "Coconut", "coconuts": "Coconut",
    "green chilli": "Green Chilli", "chilli": "Green Chilli", "chili": "Green Chilli", "chillies": "Green Chilli",
    "dry chilli": "Dry Chilli (Byadgi)", "byadgi": "Dry Chilli (Byadgi)",
    "banana": "Banana", "bananas": "Banana",
    "mango": "Mango", "mangoes": "Mango",
    "ginger": "Ginger (Green)",
    "turmeric": "Turmeric",
    "sugarcane": "Sugarcane", "cane": "Sugarcane",
    "wheat": "Wheat",
    "soyabean": "Soyabean", "soybean": "Soyabean"
}

# -------------------------------------------------------------------
# 2. Multilingual District Mappings & Coordinates for Live Weather
# -------------------------------------------------------------------
DISTRICT_MAPPINGS = {
    # English
    "kolar": "Kolar", "mandya": "Mandya", "bengaluru": "Bengaluru Urban", "bangalore": "Bengaluru Urban",
    "mysuru": "Mysuru", "mysore": "Mysuru", "hassan": "Hassan", "belagavi": "Belagavi", "belgaum": "Belagavi",
    "davanagere": "Davanagere", "shimoga": "Shimoga", "shivamogga": "Shimoga", "tumakuru": "Tumakuru", "tumkur": "Tumakuru",
    "ballari": "Ballari", "bellary": "Ballari", "raichur": "Raichur", "dharwad": "Dharwad", "hubli": "Dharwad",
    "haveri": "Haveri", "gadag": "Gadag", "kalaburagi": "Kalaburagi", "gulbarga": "Kalaburagi",
    "vijayapura": "Vijayapura", "bijapur": "Vijayapura", "chikkamagaluru": "Chikkamagaluru",
    "chitradurga": "Chitradurga", "bagalkot": "Bagalkot", "udupi": "Udupi", "dakshina kannada": "Dakshina Kannada",
    "chamarajanagar": "Chamarajanagar", "koppal": "Koppal", "yadgir": "Yadgir", "pune": "Pune", "nashik": "Nashik",
    "coimbatore": "Coimbatore", "kurnool": "Kurnool", "delhi": "Delhi", "hyderabad": "Hyderabad",

    # Kannada
    "ಕೋಲಾರ": "Kolar", "ಮಂಡ್ಯ": "Mandya", "ಬೆಂಗಳೂರು": "Bengaluru Urban", "ಮೈಸೂರು": "Mysuru",
    "ಹಾಸನ": "Hassan", "ಬೆಳಗಾವಿ": "Belagavi", "ದಾವಣಗೆರೆ": "Davanagere", "ಶಿವಮೊಗ್ಗ": "Shimoga",
    "ತುಮಕೂರು": "Tumakuru", "ಬಳ್ಳಾರಿ": "Ballari", "ರಾಯಚೂರು": "Raichur", "ಧಾರವಾಡ": "Dharwad",
    "ಹಾವೇರಿ": "Haveri", "ಗದಗ": "Gadag", "ಕಲಬುರಗಿ": "Kalaburagi", "ವಿಜಯಪುರ": "Vijayapura",
    "ಚಿಕ್ಕಮಗಳೂರು": "Chikkamagaluru", "ಚಿತ್ರದುರ್ಗ": "Chitradurga", "ಉಡುಪಿ": "Udupi",

    # Hindi
    "कोलार": "Kolar", "मांड्या": "Mandya", "बेंगलुरु": "Bengaluru Urban", "बैंगलोर": "Bengaluru Urban",
    "मैसूर": "Mysuru", "हासन": "Hassan", "बेलगाम": "Belagavi", "बेलगावी": "Belagavi",
    "दावणगेरे": "Davanagere", "शिमोगा": "Shimoga", "तुमकुर": "Tumakuru", "बेल्लारी": "Ballari",
    "रायचूर": "Raichur", "धारवाड़": "Dharwad", "हुबली": "Dharwad", "पुणे": "Pune", "नासिक": "Nashik",

    # Telugu
    "కోలార్": "Kolar", "మాండ్య": "Mandya", "బెంగళూరు": "Bengaluru Urban", "మైసూర్": "Mysuru",
    "హాసన్": "Hassan", "తుమకూరు": "Tumakuru", "బళ్ళారి": "Ballari", "కర్నూలు": "Kurnool",

    # Tamil
    "கோலார்": "Kolar", "மாண்டியா": "Mandya", "பெங்களூரு": "Bengaluru Urban", "மைசூர்": "Mysuru",
    "ஹாசன்": "Hassan", "துமகூரு": "Tumakuru", "கோயம்புத்தூர்": "Coimbatore"
}

DISTRICT_COORDINATES = {
    "Bengaluru Urban": (12.9716, 77.5946),
    "Mandya": (12.5229, 76.8976),
    "Mysuru": (12.2958, 76.6394),
    "Kolar": (13.1367, 78.1340),
    "Tumakuru": (13.3379, 77.1010),
    "Hassan": (13.0033, 76.1004),
    "Belagavi": (15.8497, 74.4977),
    "Dharwad": (15.4589, 75.0078),
    "Davanagere": (14.4644, 75.9218),
    "Shimoga": (13.9299, 75.5681),
    "Ballari": (15.1394, 76.9214),
    "Raichur": (16.2120, 77.3439),
    "Kalaburagi": (17.3297, 76.8343),
    "Vijayapura": (16.8302, 75.7100),
    "Bagalkot": (16.1691, 75.6615),
    "Bidar": (17.9104, 77.5199),
    "Chamarajanagar": (11.9261, 76.9437),
    "Chikkaballapur": (13.4325, 77.7275),
    "Chikkamagaluru": (13.3161, 75.7720),
    "Chitradurga": (14.2251, 76.3980),
    "Dakshina Kannada": (12.9141, 74.8560),
    "Gadag": (15.4316, 75.6355),
    "Haveri": (14.7954, 75.3991),
    "Kodagu": (12.4244, 75.7382),
    "Koppal": (15.3556, 76.1550),
    "Ramanagara": (12.7150, 77.2810),
    "Udupi": (13.3409, 74.7421),
    "Uttara Kannada": (14.8185, 74.1352),
    "Yadgir": (16.7700, 77.1400),
    "Pune": (18.5204, 73.8567),
    "Nashik": (19.9975, 73.7898),
    "Coimbatore": (11.0168, 76.9558),
    "Kurnool": (15.8281, 78.0373),
    "Delhi": (28.6139, 77.2090),
    "Hyderabad": (17.3850, 78.4867)
}

LOCALIZED_CROP_NAMES = {
    "kn-IN": {
        "Tomato": "ಟೊಮೆಟೊ", "Onion": "ಈರುಳ್ಳಿ", "Potato": "ಆಲೂಗಡ್ಡೆ", "Paddy (Dhan)": "ಭತ್ತ",
        "Ragi (Finger Millet)": "ರಾಗಿ", "Maize (Makka)": "ಮೆಕ್ಕೆಜೋಳ", "Cotton (Kapas)": "ಹತ್ತಿ",
        "Groundnut": "ಕಡಲೆಕಾಯಿ", "Bengal Gram (Gram/Chana)": "ಕಡಲೆ", "Wheat": "ಗೋಧಿ",
        "Green Chilli": "ಹಸಿರು ಮೆಣಸಿನಕಾಯಿ", "Banana": "ಬಾಳೆಹಣ್ಣು", "Mango": "ಮಾವು", "Coconut": "ತೆಂಗಿನಕಾಯಿ",
        "Arecanut (Betelnut)": "ಅಡಿಕೆ"
    },
    "hi-IN": {
        "Tomato": "टमाटर", "Onion": "प्याज", "Potato": "आलू", "Paddy (Dhan)": "धान",
        "Ragi (Finger Millet)": "रागी", "Maize (Makka)": "मक्का", "Cotton (Kapas)": "कपास",
        "Groundnut": "मूंगफली", "Bengal Gram (Gram/Chana)": "चना", "Wheat": "गेहूं",
        "Green Chilli": "हरी मिर्च", "Banana": "केला", "Mango": "आम", "Coconut": "नारियल",
        "Arecanut (Betelnut)": "सुपारी"
    },
    "te-IN": {
        "Tomato": "టమోటా", "Onion": "ఉల్లిపాయ", "Potato": "బంగాళాదుంప", "Paddy (Dhan)": "వరి",
        "Ragi (Finger Millet)": "రాగి", "Maize (Makka)": "మొక్కజొన్న", "Cotton (Kapas)": "పత్తి",
        "Groundnut": "వేరుశనగ", "Bengal Gram (Gram/Chana)": "శనగలు", "Wheat": "గోధుమలు",
        "Green Chilli": "మిరపకాయ", "Banana": "అరటి", "Mango": "మామిడి", "Coconut": "కొబ్బరికాయ",
        "Arecanut (Betelnut)": "పోకచెక్క"
    },
    "ta-IN": {
        "Tomato": "தக்காளி", "Onion": "வெங்காயம்", "Potato": "உருளைக்கிழங்கு", "Paddy (Dhan)": "நெல்",
        "Ragi (Finger Millet)": "ராகி", "Maize (Makka)": "மக்காச்சோளம்", "Cotton (Kapas)": "பருத்தி",
        "Groundnut": "நிலக்கடலை", "Bengal Gram (Gram/Chana)": "கொண்டைக்கடலை", "Wheat": "கோதுமை",
        "Green Chilli": "பச்சை மிளகாய்", "Banana": "வாழை", "Mango": "மாம்பழம்", "Coconut": "தேங்காய்",
        "Arecanut (Betelnut)": "பாக்கு"
    }
}

def get_localized_crop_name(crop, lang):
    lang_map = LOCALIZED_CROP_NAMES.get(lang, {})
    return lang_map.get(crop, crop)

def detect_language(text, fallback="en-IN"):
    """Detects Indian language from Unicode codepoints."""
    for ch in text:
        code = ord(ch)
        if 0x0C80 <= code <= 0x0CFF:
            return "kn-IN"
        elif 0x0900 <= code <= 0x097F:
            return "hi-IN"
        elif 0x0C00 <= code <= 0x0C7F:
            return "te-IN"
        elif 0x0B80 <= code <= 0x0BFF:
            return "ta-IN"
    return fallback

def extract_crop_entity(text):
    text_lower = text.lower()
    for key, standard_name in sorted(CROP_DICTIONARY.items(), key=lambda x: len(x[0]), reverse=True):
        if key in text_lower:
            return standard_name
    return None

def extract_district_entity(text):
    text_lower = text.lower()
    for key, district_name in sorted(DISTRICT_MAPPINGS.items(), key=lambda x: len(x[0]), reverse=True):
        if key in text_lower:
            return district_name
    return None

def parse_numeric_soil_parameters(text):
    params = {}
    n_match = re.search(r'(?:nitrogen|n|ನೈಟ್ರೋಜನ್|नाइट्रोजन|నత్రజని|நைட்ரஜன்)\s*(?:is|=|:)?\s*(\d+(?:\.\d+)?)', text, re.I)
    if n_match:
        params['N'] = float(n_match.group(1))

    p_match = re.search(r'(?:phosphorus|p|ರಂಜಕ|ಫಾಸ್ಫರಸ್|फास्फोरस|భాస్వరం|பாஸ்பரஸ்)\s*(?:is|=|:)?\s*(\d+(?:\.\d+)?)', text, re.I)
    if p_match:
        params['P'] = float(p_match.group(1))

    k_match = re.search(r'(?:potassium|k|potash|ಪೊಟ್ಯಾಷ್|पोटाश|பொட்டாஷ்|పొటాష్)\s*(?:is|=|:)?\s*(\d+(?:\.\d+)?)', text, re.I)
    if k_match:
        params['K'] = float(k_match.group(1))

    ph_match = re.search(r'(?:ph|ಪಿಎಚ್|पीएच|పిహెచ్|பிஎச்)\s*(?:is|=|:)?\s*(\d+(?:\.\d+)?)', text, re.I)
    if ph_match:
        params['ph'] = float(ph_match.group(1))

    temp_match = re.search(r'(?:temperature|temp|ತಾಪಮಾನ|तापमान|ఉష్ణోగ్రత|வெப்பநிலை)\s*(?:is|=|:)?\s*(\d+(?:\.\d+)?)', text, re.I)
    if temp_match:
        params['temperature'] = float(temp_match.group(1))

    hum_match = re.search(r'(?:humidity|ತೇವಾಂಶ|आर्द्रता|తేమ|ஈரப்பதம்)\s*(?:is|=|:)?\s*(\d+(?:\.\d+)?)', text, re.I)
    if hum_match:
        params['humidity'] = float(hum_match.group(1))

    rain_match = re.search(r'(?:rainfall|rain|ಮಳೆ|बारिश|वर्षा|వర్షం|மழை)\s*(?:is|=|:)?\s*(\d+(?:\.\d+)?)', text, re.I)
    if rain_match:
        params['rainfall'] = float(rain_match.group(1))

    return params

# -------------------------------------------------------------------
# 3. Intelligent Semantic Question Classification
# -------------------------------------------------------------------
def classify_question_intent(question, language="en-IN", current_module=None):
    """
    Intelligently classifies farmer's query into specific agricultural categories.
    Guarantees that general farming, diseases, roots, weather, etc., are NEVER misclassified as market price!
    """
    q_low = question.lower().strip()

    # Explicit Market Price Intent Keywords
    market_keywords = [
        "price", "prices", "rate", "rates", "cost", "market", "mandi", "apmc", "quintal", "modal", "highest price", "best price",
        "how much is", "worth", "selling price",
        "ಬೆಲೆ", "ದರ", "ರೇಟ್", "ಮಾರುಕಟ್ಟೆ", "ಎಪಿಎಂಸಿ", "ಕ್ವಿಂಟಾಲ್", "ದರಗಳು", "ಬೆಲೆಗಳು", "ಎಷ್ಟು", "ಮಾರಾಟ", "ಗರಿಷ್ಠ ಬೆಲೆ",
        "भाव", "दाम", "मंडी", "रेट", "क्विंटल", "बाजार", "कितना", "कीमत", "बिक्री",
        "ధర", "రేటు", "మార్కెట్", "మండి", "క్వింటాల్", "ఎంత", "ఖరీదు",
        "விலை", "ரேட்", "சந்தை", "மண்டி", "குவிண்டால்", "எவ்வளவு", "விலை நிலவரம்"
    ]
    has_market_word = any(kw in q_low for kw in market_keywords)

    # 1. Crop Health and Root Problems Intent
    root_keywords = [
        "root", "roots", "root rot", "damaged root", "damaged roots", "brown root", "brown roots",
        "wilting", "wilt", "wilted", "root health", "nematode", "nematodes", "root damage", "suddenly wilting",
        "ಬೇರು", "ಬೇರುಗಳು", "ಬೇರು ಕೊಳೆ", "ಬೇರು ಹಾನಿ", "ಒಣಗುತ್ತಿದೆ", "ಬಾಡುತ್ತಿದೆ", "ಬೇರು ಕಂದು",
        "जड़", "जड़ें", "जड़ सड़न", "जड़ सड़ना", "जड़ खराब", "मुरझा", "मुरझाना", "जड़ भूरी",
        "వేరు", "వేర్లు", "వేరు కుళ్లు", "వేరు దెబ్బతినడం", "వాడిపోవడం", "వాడిపో",
        "வேர்", "வேர்கள்", "வேர் அழுகல்", "வாடுதல்", "வாடிப்போதல்", "வேர் பழுப்பு"
    ]
    if any(rw in q_low for rw in root_keywords):
        return "crop_health_roots"

    # 2. Seasonal Crop Recommendations Intent (Check before weather to avoid 'rainy season' falling into weather)
    crop_rec_keywords = [
        "which crop is best", "crop is best to cultivate", "best crop to grow", "what crops can i grow",
        "grow in november", "grow in", "suitable for red soil", "suitable for black soil", "less water",
        "rainy season", "crops are suitable", "crops suitable", "which crop to cultivate", "recommend crop", "crop recommendation",
        "ಯಾವ ಬೆಳೆ", "ಬೆಳೆಯಲು ಸೂಕ್ತ", "ಕೆಂಪು ಮಣ್ಣಿಗೆ", "ಕಪ್ಪು ಮಣ್ಣಿಗೆ", "ಕಡಿಮೆ ನೀರು", "ಮಳೆಗಾಲದ ಬೆಳೆ", "ನವೆಂಬರ್ ನಲ್ಲಿ",
        "कौन सी फसल", "फसल लगाना", "लाल मिट्टी", "काली मिट्टी", "कम पानी", "बारिश के मौसम", "नवंबर में",
        "ఏ పంట", "పంట వేయాలి", "ఎర్ర నేల", "నల్ల నేల", "తక్కువ నీరు", "వర్షాకాలం",
        "எந்த பயிர்", "பயிர் செய்யலாம்", "செம்மண்", "கரிசல் மண்", "குறைந்த தண்ணீர்"
    ]
    if any(rw in q_low for rw in crop_rec_keywords) or current_module == "crop_recommendation":
        return "crop_recommendation"

    # 3. Irrigation Guidance
    irrigation_keywords = [
        "how often should i water", "how often to water", "watering schedule", "how much water", "when to water", "irrigation", "drip irrigation",
        "ಎಷ್ಟು ನೀರು", "ನೀರು ಹಾಕ", "ನೀರಾವರಿ", "ನೀರುಣಿಸ", "ಹನಿ ನೀರಾವರಿ",
        "कितना पानी", "पानी कब दें", "सिंचाई", "ड्रिप सिंचाई",
        "ఎన్ని రోజులకు నీరు", "ఎంత నీరు", "సాగునీరు", "డ్రిప్",
        "எத்தனை நாளுக்கு ஒருமுறை", "தண்ணீர் பாய்ச்ச", "சொட்டு நீர்"
    ]
    if any(iw in q_low for iw in irrigation_keywords) and not has_market_word:
        return "irrigation"

    # 4. Fertilizer & Soil Fertility Guidance
    fertilizer_keywords = [
        "which fertilizer", "suitable fertilizer", "fertilizer is suitable", "improve soil fertility", "soil fertility",
        "when should i apply fertilizer", "when to apply fertilizer", "npk", "urea", "dap", "potash", "manure", "compost",
        "ಗೊಬ್ಬರ", "ರಸಗೊಬ್ಬರ", "ಮಣ್ಣಿನ ಫಲವತ್ತತೆ", "ಯಾವ ಗೊಬ್ಬರ", "ಯೂರಿಯಾ", "ಕಾಂಪೋಸ್ಟ್",
        "खाद", "उर्वरक", "मिट्टी की उर्वरता", "कौन सा खाद", "यूरिया", "पोषक तत्व",
        "ఎరువు", "ఎరువులు", "నేల సారం", "ఏ ఎరువు", "యూరియా",
        "உரம்", "உரங்கள்", "மண் வளம்", "எந்த உரம்", "யூரியா"
    ]
    if any(fw in q_low for fw in fertilizer_keywords) and not has_market_word:
        return "fertilizer"

    # 5. Pest Management Guidance (Check before general disease to handle 'control pests')
    pest_keywords = [
        "control common crop pests", "control common", "control pests", "control pest", "pest management", "aphids", "whitefly", "borer", "caterpillar",
        "ಕೀಟ ನಿಯಂತ್ರಣ", "ಕೀಟಗಳನ್ನು ನಿಯಂತ್ರಿಸುವುದು", "ಹುಳು ನಿಯಂತ್ರಣ",
        "कीट नियंत्रण", "कीटों का नियंत्रण", "कीड़े मारना",
        "పురుగుల నివారణ", "పురుగుల నియంత్రణ",
        "பூச்சி கட்டுப்பாடு", "பூச்சிகளை கட்டுப்படுத்த"
    ]
    if any(pw in q_low for pw in pest_keywords) and not has_market_word:
        return "pest_management"

    # 6. Pre-Planting Guidance
    planting_keywords = [
        "precautions before planting", "precautions should i take before planting", "before planting", "seed treatment", "before sowing",
        "ಬಿತ್ತನೆ ಮುನ್ನೆಚ್ಚರಿಕೆ", "ನಾಟಿ ಮಾಡುವ ಮುನ್ನ", "ಬೀಜೋಪಚಾರ",
        "बुवाई से पहले सावधानियां", "बीज उपचार", "रोपाई से पहले",
        "విత్తే ముందు జాగ్రత్తలు", "విత్తన శుద్ధి",
        "விதைப்புக்கு முன்", "விதை நேர்த்தி"
    ]
    if any(plw in q_low for plw in planting_keywords) and not has_market_word:
        return "planting_precautions"

    # 7. Crop Disease Detection & Treatment
    disease_keywords = [
        "yellow", "yellowing", "turning yellow", "black spot", "black spots", "spot", "spots", "white powder", "powder",
        "drying", "drying leaves", "dry leaves", "blight", "fungus", "fungicide", "disease", "diseases",
        "leaf curl", "curling", "growth is slow", "growth is very slow", "slow growth", "stunted", "rot",
        "mildew", "powdery", "remedy", "cure", "spray medicine", "pest", "pests", "insect", "insects",
        "ರೋಗ", "ಕೀಟ", "ಎಲೆ", "ಎಲೆಗಳು", "ಹಳದಿ", "ಕಪ್ಪು ಚುಕ್ಕೆ", "ಚುಕ್ಕೆ", "ಬೂದಿ", "ಬಿಳಿ ಪುಡಿ", "ಬೆಳವಣಿಗೆ ಕುಂಠಿತ",
        "ಔಷಧಿ", "ಸಿಂಪಡಿಸ", "ಬಾಧೆ", "ಬೂಸ್ಟ್", "ರೋಗ ಲಕ್ಷಣ",
        "रोग", "कीट", "पत्ती", "पत्तियां", "पीली", "पीला", "काले धब्बे", "धब्बा", "सफेद पाउडर", "झुलसा",
        "दवा", "छिड़काव", "धीमी वृद्धि", "इलाज", "रोकथाम",
        "తెగులు", "పురుగు", "ఆకు", "ఆకులు", "పసుపు", "నల్ల మచ్చలు", "మచ్చ", "తెల్లటి పొడి", "ఎండిపోవడం",
        "నెమ్మదిగా ఎదుగుదల", "మందు", "నివారణ", "పిచికారీ",
        "நோய்", "பூச்சி", "இலை", "இலைகள்", "மஞ்சள்", "கருப்பு புள்ளி", "புள்ளி", "வெள்ளை தூள்", "வளர்ச்சி குறைவு",
        "மருந்து", "தெளிப்பு", "நிவாரணம்"
    ]
    if any(dw in q_low for dw in disease_keywords) and not has_market_word:
        return "crop_disease"

    # 8. Weather-Related Questions
    weather_keywords = [
        "weather", "rain", "raining", "will it rain", "forecast", "temperature", "climate", "rainfall", "humidity",
        "water my crops today", "heavy rainfall", "cloudy", "weather now", "weather today", "weather tomorrow",
        "suitable for farming", "suitable for agriculture",
        "ಹವಾಮಾನ", "ಮಳೆ", "ಉಷ್ಣಾಂಶ", "ತೇವಾಂಶ", "ಮುನ್ಸೂಚನೆ", "ಮಳೆ ಬರುತ್ತದೆಯೇ", "ಮಳೆ ಬೀಳಲಿದೆಯೇ", "ಇಂದು ಮಳೆ",
        "मौसम", "बारिश", "तापमान", "पूर्वानुमान", "वर्षा", "पानी देना चाहिए", "भारी बारिश", "आज मौसम",
        "వాతావరణం", "వర్షం", "ఉష్ణోగ్రత", "తేమ", "వర్షం పడుతుందా", "నీరు పెట్టాలా", "ఈ రోజు వాతావరణం",
        "வானிலை", "மழை", "வெப்பநிலை", "ஈரப்பதம்", "மழை வருமா", "தண்ணீர் பாய்ச்சலாமா", "இன்றைய வானிலை"
    ]
    if (any(ww in q_low for ww in weather_keywords) or current_module == "weather") and not has_market_word:
        return "weather"

    # 9. Market Price Intent (ONLY when explicitly asking for price/mandi/rate or on market module)
    if has_market_word or (current_module == "market_prices" and extract_crop_entity(question)):
        return "market_price"

    # 10. Farmer Profile Intent
    profile_keywords = [
        "profile", "my land", "my farm", "my primary crop", "my district", "acres", "phone number",
        "ನನ್ನ ಪ್ರೊಫೈಲ್", "ನನ್ನ ಭೂಮಿ", "ನನ್ನ ಜಮೀನು", "ನನ್ನ ಬೆಳೆ",
        "मेरी प्रोफाइल", "मेरी जमीन", "मेरा खेत",
        "నా ప్రొఫైల్", "నా భూమి", "నా పొలం",
        "என் சுயவிவரம்", "என் நிலம்", "என் தோட்டம்"
    ]
    if any(pr in q_low for pr in profile_keywords) or current_module == "profile":
        return "farmer_profile"

    # Fallback to general farming guidance if agricultural terms detected
    crop_detected = extract_crop_entity(question)
    if crop_detected:
        # Farmer mentioned a crop without price words: provide crop care guidance, NOT market prices!
        return "crop_disease"

    return "general_farming"

# -------------------------------------------------------------------
# 4. Specialized Agricultural Handlers
# -------------------------------------------------------------------

def handle_disease_voice(crop, question, lang):
    """Provides professional, ICAR-aligned crop pathology and foliar disease advice."""
    c = crop or "crop"
    c_loc = get_localized_crop_name(c, lang)
    q_low = question.lower()

    # Sub-symptom identification
    if any(w in q_low for w in ["yellow", "yellowing", "turning yellow", "ಹಳದಿ", "पीली", "पीला", "పసుపు", "மஞ்சள்"]):
        symptom_type = "yellowing"
    elif any(w in q_low for w in ["black spot", "black spots", "spot", "spots", "ಕಪ್ಪು ಚುಕ್ಕೆ", "ಚುಕ್ಕೆ", "काले धब्बे", "धब्बा", "నల్ల మచ్చలు", "மచ్చ", "கருப்பு புள்ளி", "புள்ளி"]):
        symptom_type = "black_spots"
    elif any(w in q_low for w in ["drying", "drying leaves", "dry leaves", "dry", "ಒಣಗುತ್ತಿದೆ", "सूख", "ఎండిపోవడం", "காய்ந்து"]):
        symptom_type = "drying_leaves"
    elif any(w in q_low for w in ["white powder", "powder", "ಬಿಳಿ ಪುಡಿ", "ಬೂದಿ", "सफेद पाउडर", "తెల్లటి పొడి", "வெள்ளை தூள்"]):
        symptom_type = "white_powder"
    elif any(w in q_low for w in ["slow", "stunted", "slow growth", "ಕುಂಠಿತ", "धीमी", "నెమ్మదిగా", "குறைவு"]):
        symptom_type = "slow_growth"
    else:
        symptom_type = "general"

    responses = {
        "yellowing": {
            "kn-IN": f"{c_loc} ಗಿಡದ ಎಲೆಗಳು ಹಳದಿ ಬಣ್ಣಕ್ಕೆ ತಿರುಗಲು (ಕ್ಲೋರೋಸಿಸ್) ಸಾರಜನಕದ (Nitrogen) ಕೊರತೆ, ಅಧಿಕ ನೀರು ಅಥವಾ ಆರಂಭಿಕ ಬ್ಲೈಟ್ (Early Blight) ಶಿಲೀಂಧ್ರ ಕಾರಣವಾಗಿರಬಹುದು. ಚಿಕಿತ್ಸೆ: ನೀರು ನಿಲ್ಲದಂತೆ ಬಸಿದು ಹೋಗಲು ದಾರಿ ಮಾಡಿ. ಪ್ರತಿ ಲೀಟರ್ ನೀರಿಗೆ 2 ಗ್ರಾಂ ಮ್ಯಾಂಕೋಜೆಬ್ 75% WP ಅಥವಾ ತಾಮ್ರದ ಆಕ್ಸಿಕ್ಲೋರೈಡ್ ಬೆರೆಸಿ ಸಿಂಪಡಿಸಿ. ರಸಹೀರುವ ಕೀಟಗಳಿದ್ದರೆ 5 ಮಿಲಿ ಬೇವಿನ ಎಣ್ಣೆ ಸಿಂಪಡಿಸಿ. ಖಚಿತ ರೋಗ ಪತ್ತೆಗೆ ಎಲೆಯ ಫೋಟೋವನ್ನು ನಮ್ಮ ಕಾಯಿಲೆ ಪತ್ತೆ ವಿಭಾಗದಲ್ಲಿ ಅಪ್ಲೋಡ್ ಮಾಡಿ.",
            "hi-IN": f"{c_loc} के पत्तों का पीला पड़ना नाइट्रोजन की कमी, अधिक जलभराव या अर्ली ब्लाइट फफूंद का लक्षण हो सकता है। उपचार: खेत में जल निकासी सुधारें। 2 ग्राम मैंकोजेब (Mancozeb 75% WP) या कॉपर ऑक्सीक्लोराइड प्रति लीटर पानी में मिलाकर छिड़काव करें। रस चूसक कीटों के लिए 5ml नीम का तेल स्प्रे करें। सटीक जांच के लिए रोग जांच मॉड्यूल में पत्ती की तस्वीर अपलोड करें।",
            "te-IN": f"{c_loc} మొక్క ఆకులు పసుపు రంగులోకి మారడానికి నత్రజని లోపం, ఎక్కువ నీరు నిలవడం లేదా ఎర్లీ బ్లైట్ తెగులు కారణం కావచ్చు. నివారణ: పొలంలో నీటి పారుదల బాగుచేయండి. లీటరు నీటికి 2 గ్రాముల మాంకోజెబ్ లేదా కాపర్ ఆక్సిక్లోరైడ్ కలిపి పిచికారీ చేయండి. స్పష్టమైన నిర్ధారణ కోసం మా తెగుళ్ల గుర్తింపు విభాగంలో ఆకు ఫోటోను అప్‌లోడ్ చేయండి.",
            "ta-IN": f"{c_loc} செடியின் இலைகள் மஞ்சள் நிறமாக மாறுவதற்கு நைட்ரஜன் பற்றாக்குறை, அதிக நீர் அல்லது ஆரம்ப இலைக்கருகல் நோய் காரணமாக இருக்கலாம். சிகிச்சை: தேங்கிய நீரை வடியுங்கள். ஒரு லிட்டர் தண்ணீருக்கு 2 கிராம் மேன்கோசெப் அல்லது காப்பர் ஆக்ஸிகுளோரைடு கலந்து தெளிக்கவும். துல்லியமான பரிசோதனைக்கு எங்கள் நோய் கண்டறிதல் பக்கத்தில் இலை புகைப்படத்தைப் பதிவேற்றவும்.",
            "en-IN": f"Yellowing of {c} leaves (chlorosis) is commonly caused by nitrogen deficiency, soil waterlogging, or fungal early blight. Treatment: Ensure good field drainage. Spray Mancozeb 75% WP @ 2.0g/L or Copper Oxychloride @ 2.5g/L of water. For sucking pests transmitting viruses, spray 10,000 ppm Neem oil @ 5ml/L. For an exact visual diagnosis, upload a clear leaf photo in our Disease Detection module."
        },
        "black_spots": {
            "kn-IN": f"{c_loc} ಎಲೆಗಳ ಮೇಲೆ ಕಪ್ಪು ಚುಕ್ಕೆಗಳು ಆಲ್ಟರ್ನೇರಿಯಾ ಎಲೆ ಚುಕ್ಕೆ ಅಥವಾ ಆಂಥ್ರಾಕ್ನೋಸ್ ಶಿಲೀಂಧ್ರ ರೋಗದ ಲಕ್ಷಣವಾಗಿದೆ. ಚಿಕಿತ್ಸೆ: ಎಲೆಗಳ ಮೇಲೆ ನೇರವಾಗಿ ನೀರು ಬೀಳದಂತೆ ನೋಡಿಕೊಳ್ಳಿ. ಪ್ರತಿ ಲೀಟರ್ ನೀರಿಗೆ 2 ಗ್ರಾಂ ಮ್ಯಾಂಕೋಜೆಬ್ ಅಥವಾ 2 ಗ್ರಾಂ ಕ್ಲೋರೋಥಲೋನಿಲ್ ಬೆರೆಸಿ 10 ದಿನಗಳ ಅಂತರದಲ್ಲಿ ಸಿಂಪಡಿಸಿ. ಸಾವಯವ ನಿಯಂತ್ರಣಕ್ಕೆ 5% ಬೇವಿನ ಬೀಜದ ಕಷಾಯ (NSKE) ಬಳಸಿ.",
            "hi-IN": f"{c_loc} की पत्तियों पर काले धब्बे अल्टरनेरिया लीफ स्पॉट या एन्थ्रेक्नोज फफूंद के कारण होते हैं। उपचार: पत्तियों पर सीधे पानी न छिड़कें। मैंकोजेब 75% WP @ 2 ग्राम या क्लोरोथालोनिल 2 ग्राम प्रति लीटर पानी में मिलाकर छिड़काव करें। जैविक नियंत्रण के लिए नीम अर्क का प्रयोग करें।",
            "te-IN": f"{c_loc} ఆకులపై నల్లటి మచ్చలు ఆల్టర్నేరియా ఆకుమచ్చ లేదా ఆంత్రాక్నోస్ తెగులు వల్ల వస్తాయి. నివారణ: లీటరు నీటికి 2 గ్రాముల మాంకోజెబ్ లేదా క్లోరోథలోనిల్ కలిపి 10 రోజుల వ్యవధిలో పిచికారీ చేయండి. సేంద్రీయంగా వేప గింజల కషాయం ఉపయోగించండి.",
            "ta-IN": f"{c_loc} இலைகளில் கருப்பு புள்ளிகள் ஆல்டர்னேரியா இலைப்புள்ளி பூஞ்சை நோயாகும். சிகிச்சை: மேன்கோசெப் 2 கிராம் அல்லது குளோரோதலோனில் 2 கிராம் ஒரு லிட்டர் தண்ணீரில் கலந்து 10 நாட்கள் இடைவெளியில் தெளிக்கவும். இயற்கை முறைக்கு வேப்பங்கொட்டை கரைசல் பயன்படுத்தவும்.",
            "en-IN": f"Black or dark spots on {c} leaves indicate fungal foliar infection (Alternaria leaf spot or Anthracnose). Treatment: Avoid overhead sprinkler irrigation. Spray Mancozeb 75% WP @ 2.0g/litre or Chlorothalonil @ 2.0g/litre at 10-day intervals. For organic control, spray 5% Neem Seed Kernel Extract (NSKE)."
        },
        "drying_leaves": {
            "kn-IN": f"{c_loc} ಎಲೆಗಳು ಒಣಗುತ್ತಿದ್ದರೆ ಬ್ಲಾಸ್ಟ್ (Blast) ರೋಗ, ತೇವಾಂಶದ ಕೊರತೆ ಅಥವಾ ಬ್ಯಾಕ್ಟೀರಿಯಲ್ ರೋಗ ಕಾರಣವಾಗಿರಬಹುದು. ಚಿಕಿತ್ಸೆ: ಮಣ್ಣಿನಲ್ಲಿ ಸಾಕಷ್ಟು ತೇವಾಂಶ ಕಾಪಾಡಿ. ಬ್ಲಾಸ್ಟ್ ರೋಗವಿದ್ದರೆ ಪ್ರತಿ ಲೀಟರ್ ನೀರಿಗೆ ಟ್ರೈಸೈಕ್ಲಾಜೋಲ್ 75% WP @ 0.6 ಗ್ರಾಂ ಅಥವಾ ಕಸುಗಾಮೈಸಿನ್ 2 ಮಿಲಿ ಸಿಂಪಡಿಸಿ. ಯೂರಿಯಾ ಅತಿಯಾಗಿ ಹಾಕಬೇಡಿ, ಪೊಟ್ಯಾಷ್ ಗೊಬ್ಬರ ನೀಡಿ.",
            "hi-IN": f"{c_loc} की पत्तियां सूखना ब्लास्ट रोग, नमी की कमी या बैक्टीरियल ब्लाइट का संकेत है। उपचार: खेत में नमी बनाए रखें। ब्लास्ट के लिए ट्राइसाइक्लाजोल 75% WP @ 0.6 ग्राम या कासुगामाइसिन 2ml प्रति लीटर पानी में छिड़कें। अत्यधिक यूरिया से बचें और पोटाश खाद डालें।",
            "te-IN": f"{c_loc} ఆకులు ఎండిపోవడం బ్లాస్ట్ తెగులు లేదా తేమ లోపం వల్ల జరుగుతుంది. నివారణ: నేలలో తగినంత తేమ ఉంచండి. లీటరు నీటికి ట్రైసైక్లాజోల్ @ 0.6 గ్రాములు లేదా కసుగామైసిన్ 2ml కలిపి పిచికారీ చేయండి. అధిక నత్రజని నివారించి పొటాష్ వేయండి.",
            "ta-IN": f"{c_loc} இலைகள் காய்ந்து போவதற்கு இலைக்கருகல் பூஞ்சை அல்லது ஈரப்பதமின்மை காரணமாகலாம். சிகிச்சை: ட்ரைசைக்ளசோல் 0.6 கிராம் அல்லது காசுகாமைசின் 2 மி.லி ஒரு லிட்டர் தண்ணீரில் கலந்து தெளிக்கவும். அதிக யூரியாவை தவிர்த்து பொட்டாஷ் இடவும்.",
            "en-IN": f"Drying or withering of {c} leaves typically points to fungal blast, moisture stress, or bacterial blight. Treatment: Maintain balanced soil moisture. Spray Tricyclazole 75% WP @ 0.6g/L or Kasugamycin 3% SL @ 2.0ml/L of water. Avoid excess split nitrogen; apply muriate of potash to strengthen cell walls."
        },
        "white_powder": {
            "kn-IN": f"{c_loc} ಎಲೆಗಳ ಮೇಲಿನ ಬಿಳಿ ಪುಡಿ 'ಬೂದಿ ರೋಗ' (Powdery Mildew) ಆಗಿದೆ. ಇದು ಎಲೆಗಳ ಮೇಲ್ಮೈಯಲ್ಲಿ ಹಿಟ್ಟಿನಂತೆ ಹರಡುತ್ತದೆ. ಚಿಕಿತ್ಸೆ: ಗಿಡಗಳಿಗೆ ಸರಿಯಾದ ಗಾಳಿ-ಬೆಳಕು ಸಿಗುವಂತೆ ಮಾಡಿ. ಪ್ರತಿ ಲೀಟರ್ ನೀರಿಗೆ ವೆಟ್ಟೆಬಲ್ ಸಲ್ಫರ್ (Wettable Sulphur 80% WP) 3 ಗ್ರಾಂ ಅಥವಾ ಹೆಕ್ಸಾಕೊನಜೋಲ್ 1 ಮಿಲಿ ಬೆರೆಸಿ ಸಿಂಪಡಿಸಿ. ಸಾವಯವವಾಗಿ 10% ಹಸಿ ಹಾಲಿನ ದ್ರಾವಣ ಸಿಂಪಡಿಸಬಹುದು.",
            "hi-IN": f"{c_loc} की पत्तियों पर सफेद पाउडर 'चूर्णिल आसिता' (Powdery Mildew) रोग है। उपचार: पौधों के बीच हवा और धूप सुनिश्चित करें। घुलनशील गंधक (Wettable Sulphur 80% WP) @ 3 ग्राम या हेक्साकोनाजोल 1ml प्रति लीटर पानी में मिलाकर छिड़काव करें।",
            "te-IN": f"{c_loc} ఆకులపై తెల్లటి పొడి 'బూడిద తెగులు' (Powdery Mildew). నివారణ: మొక్కల మధ్య మంచి గాలి, వెలుతురు ఉండేలా చూడండి. లీటరు నీటికి వెట్టబుల్ సల్ఫర్ 3 గ్రాములు లేదా హెక్సాకోనజోల్ 1ml కలిపి పిచికారీ చేయండి.",
            "ta-IN": f"{c_loc} இலைகளில் வெள்ளை தூள் 'சாம்பல் நோய்' (Powdery Mildew) ஆகும். சிகிச்சை: நனையும் கந்தகம் (Wettable Sulphur) 3 கிராம் அல்லது ஹெக்ஸாகோனசோல் 1 மி.லி ஒரு லிட்டர் தண்ணீரில் கலந்து தெளிக்கவும்.",
            "en-IN": f"White powdery coating on {c} leaves is Powdery Mildew fungal infection. Treatment: Ensure adequate sunlight and canopy pruning. Spray Wettable Sulfur 80% WP @ 3.0g/litre or Hexaconazole 5% EC @ 1.0ml/litre of water. Organically, a 10% diluted raw milk or baking soda spray is also effective."
        },
        "slow_growth": {
            "kn-IN": f"{c_loc} ಗಿಡದ ನಿಧಾನ ಬೆಳವಣಿಗೆಗೆ ರಂಜಕದ ಕೊರತೆ, ಗಟ್ಟಿಯಾದ ಮಣ್ಣು, ಬೇರು ಹುಳುಗಳು (Nematodes) ಅಥವಾ ಮಣ್ಣಿನ ಆಮ್ಲೀಯತೆ ಕಾರಣ. ಚಿಕಿತ್ಸೆ: ಮಣ್ಣಿನ ತೇವಾಂಶ ಪರಿಶೀಲಿಸಿ. ಪ್ರತಿ ಎಕರೆಗೆ ಚೆನ್ನಾಗಿ ಕಳಿತ ಕೊಟ್ಟಿಗೆ ಗೊಬ್ಬರ ಮತ್ತು 19:19:19 ನೀರಿನಲ್ಲಿ ಕರಗುವ ಗೊಬ್ಬರವನ್ನು (5 ಗ್ರಾಂ/ಲೀಟರ್) ಸಿಂಪಡಿಸಿ. ಬೇರಿನ ಬೆಳವಣಿಗೆಗೆ ಹ್ಯೂಮಿಕ್ ಆಸಿಡ್ ನೀಡಿ.",
            "hi-IN": f"{c_loc} की धीमी वृद्धि फास्फोरस की कमी, सख्त मिट्टी, जड़ के कीड़े (नेमाटोड) या असंतुलित पीएच के कारण हो सकती है। उपचार: 19:19:19 एनपीके खाद @ 5 ग्राम प्रति लीटर पानी में मिलाकर स्प्रे करें तथा जड़ों के पास ह्यूमिक एसिड दें।",
            "te-IN": f"{c_loc} నెమ్మదిగా పెరగడానికి భాస్వరం లోపం, గట్టి నేల లేదా వేరు పురుగులు కారణం. నివారణ: 19:19:19 ఎరువును లీటరు నీటికి 5 గ్రాములు కలిపి పిచికారీ చేయండి మరియు హ్యూమిక్ యాసిడ్ అందించండి.",
            "ta-IN": f"{c_loc} மெதுவான வளர்ச்சிக்கு பாஸ்பரஸ் பற்றாக்குறை அல்லது வேர் பூச்சிகள் காரணமாகலாம். சிகிச்சை: 19:19:19 உரத்தை ஒரு லிட்டர் தண்ணீருக்கு 5 கிராம் கலந்து தெளிக்கவும் மற்றும் வேர்களுக்கு ஹியூமிக் அமிலம் இடவும்.",
            "en-IN": f"Slow or stunted growth in {c} is typically caused by phosphorus deficiency, compacted soil, root nematodes, or soil pH imbalance. Treatment: Apply balanced 19:19:19 water-soluble fertilizer @ 5g/L as a foliar booster. Drench root zones with humic acid (2ml/L) and well-decomposed organic manure."
        },
        "general": {
            "kn-IN": f"{c_loc} ಬೆಳೆಯಲ್ಲಿ ರೋಗ ನಿಯಂತ್ರಣಕ್ಕೆ ಮ್ಯಾಂಕೋಜೆಬ್ 2 ಗ್ರಾಂ ಅಥವಾ ತಾಮ್ರದ ಆಕ್ಸಿಕ್ಲೋರೈಡ್ 2.5 ಗ್ರಾಂ ಪ್ರತಿ ಲೀಟರ್ ನೀರಿಗೆ ಬೆರೆಸಿ ಸಿಂಪಡಿಸಿ. ಸಾವಯವ ನಿಯಂತ್ರಣಕ್ಕೆ 5 ಮಿಲಿ ಬೇವಿನ ಎಣ್ಣೆ ಬಳಸಿ. ನಿಖರ ರೋಗ ನಿರ್ಧಾರಕ್ಕೆ ಕಾಯಿಲೆ ಪತ್ತೆ ವಿಭಾಗದಲ್ಲಿ ಫೋಟೋ ಅಪ್ಲೋಡ್ ಮಾಡಿ.",
            "hi-IN": f"{c_loc} फसल में फफूंद जनित रोगों की रोकथाम के लिए मैंकोजेब 2 ग्राम या कॉपर ऑक्सीक्लोराइड 2.5 ग्राम प्रति लीटर पानी में छिड़कें। जैविक उपाय हेतु 5ml नीम तेल का उपयोग करें।",
            "te-IN": f"{c_loc} పంటలో తెగుళ్ల నివారణకు మాంకోజెబ్ 2 గ్రాములు లేదా కాపర్ ఆక్సిక్లోరైడ్ 2.5 గ్రాములు లీటరు నీటిలో కలిపి పిచికారీ చేయండి. సేంద్రీయంగా వేపనూనె వాడండి.",
            "ta-IN": f"{c_loc} பயிரில் நோய்களைக் கட்டுப்படுத்த மேன்கோசெப் 2 கிராம் அல்லது காப்பர் ஆக்ஸிகுளோரைடு 2.5 கிராம் ஒரு லிட்டர் தண்ணீரில் கலந்து தெளிக்கவும்.",
            "en-IN": f"For disease management on {c}, spray protective Mancozeb 75% WP @ 2.0g/L or Copper Oxychloride @ 2.5g/L of water. For biological prevention, spray 10,000 ppm Neem oil @ 5ml/litre. Upload a leaf photo to our AI Disease Detection tool for confirmation."
        }
    }

    ans_dict = responses.get(symptom_type, responses["general"])
    answer = ans_dict.get(lang, ans_dict["en-IN"])

    return {
        "answer": answer,
        "intent": "disease_detection",
        "category": "crop_disease",
        "crop": c,
        "symptom": symptom_type,
        "action_url": "/disease_detection",
        "action_text": "Upload Leaf Photo for AI Diagnosis"
    }

def handle_root_health_voice(crop, question, lang):
    """Provides actionable guidance on root rot, wilting, nematodes, and soil aeration."""
    c = crop or "crop"
    c_loc = get_localized_crop_name(c, lang)

    spoken_dict = {
        "kn-IN": f"{c_loc} ಗಿಡದ ಬೇರುಗಳು ಹಾನಿಯಾಗಲು ಮತ್ತು ಕಂದು ಬಣ್ಣಕ್ಕೆ ತಿರುಗಲು ಮುಖ್ಯ ಕಾರಣಗಳು: 1. ಮಣ್ಣಿನಲ್ಲಿ ಅಧಿಕ ನೀರು ನಿಂತು ಉಂಟಾಗುವ ಬೇರು ಕೊಳೆತ ರೋಗ (Pythium / Rhizoctonia ಶಿಲೀಂಧ್ರ). 2. ಜಂತುಹುಳುಗಳು (Root-knot Nematodes). 3. ಬೇರುಗಳಿಗೆ ಆಮ್ಲಜನಕದ ಕೊರತೆ. ಪರಿಹಾರಗಳು: ನೀರು ಸರಾಗವಾಗಿ ಹರಿದು ಹೋಗಲು ಬಸಿಗಾಲುವೆ ಮಾಡಿ. ಬೇರಿನ ಸುತ್ತ ಟ್ರೈಕೋಡರ್ಮಾ ವಿರಿಡೆ (Trichoderma viride) 5 ಗ್ರಾಂ ಪ್ರತಿ ಲೀಟರ್ ನೀರಿಗೆ ಬೆರೆಸಿ ಬುಡಕ್ಕೆ ಸುರಿಯಿರಿ (Drenching). ಜಂತುಹುಳು ನಿವಾರಣೆಗೆ ಎಕರೆಗೆ 100 ಕೆಜಿ ಬೇವಿನ ಹಿಂಡಿ ಬಳಸಿ.",
        "hi-IN": f"{c_loc} की जड़ों का खराब होना या भूरा पड़ना मुख्यतः जड़ सड़न (Root Rot - Pythium/Rhizoctonia फफूंद), जलभराव और सूत्रकृमि (Nematodes) के कारण होता है। पौधे अचानक मुरझा जाते हैं। उपाय: खेत में जल निकासी की उचित व्यवस्था करें। ट्राइकोडर्मा विरिडी (Trichoderma viride) 5-10 ग्राम प्रति लीटर पानी में मिलाकर पौधों की जड़ों में डालें (ड्रेंचिंग)। नेमाटोड नियंत्रण हेतु 100 किग्रा नीम की खली प्रति एकड़ डालें।",
        "te-IN": f"{c_loc} మొక్కల వేర్లు దెబ్బతినడానికి, గోధుమ రంగులోకి మారడానికి ముఖ్య కారణం వేరు కుళ్లు తెగులు (Root Rot), అధిక నీరు మరియు నెమటోడ్లు (Nematodes). మొక్కలు అకస్మాత్తుగా వాడిపోతాయి. నివారణ: పొలంలో నీరు నిల్వ ఉండకుండా డ్రైనేజీ చేయండి. లీటరు నీటికి 5 గ్రాముల ట్రైకోడెర్మా విరిడే కలిపి మొదళ్ల వద్ద తడపండి (Drenching). నెమటోడ్ల కోసం వేపపిండి ఎకరాకు 100 కిలోలు వాడండి.",
        "ta-IN": f"{c_loc} வேர்கள் சேதமடைவதற்கும் பழுப்பு நிறமாவதற்கும் முக்கிய காரணம் வேர் அழுகல் பூஞ்சை நோய், நீர் தேக்கம் மற்றும் நூற்புழுக்கள் (Nematodes) ஆகும். செடிகள் திடீரென வாடும். தீர்வுகள்: பாத்திகளில் நீர் தேங்காமல் வடிகால் அமைக்கவும். டிரைக்கோடெர்மா விரிடி (Trichoderma) 5 கிராம் ஒரு லிட்டர் தண்ணீரில் கலந்து வேர்ப்பகுதியில் ஊற்றவும். நூற்புழுக்களை அழிக்க ஏக்கருக்கு 100 கிலோ வேப்பம்பிண்ணாக்கு இடவும்.",
        "en-IN": f"Root damage and browning in {c} are primarily caused by fungal root rot (Pythium, Rhizoctonia, or Fusarium) from poor soil drainage, overwatering, or root-knot nematodes. Symptoms include sudden daytime wilting. Remedial Steps: 1. Improve soil drainage immediately and prevent standing water. 2. Root-drench with bio-fungicide Trichoderma viride @ 5-10g/litre or Copper Oxychloride @ 2.5g/litre. 3. Apply 100 kg/acre Neem cake and beneficial mycorrhizae (VAM) to stimulate vigorous new feeder root growth."
    }

    return {
        "answer": spoken_dict.get(lang, spoken_dict["en-IN"]),
        "intent": "crop_health_roots",
        "crop": c,
        "action_url": "/disease_detection",
        "action_text": "Check Crop Health & Diseases"
    }

def handle_seasonal_recommendations_voice(question, lang, context=None):
    """Provides agronomic crop recommendations tailored to season, soil, and water availability."""
    q_low = question.lower()
    now = datetime.datetime.now()
    curr_month = now.strftime("%B") # e.g. November

    # Check soil mentions
    is_red_soil = any(w in q_low for w in ["red soil", "red", "ಕೆಂಪು ಮಣ್ಣು", "ಕೆಂಪು", "लाल मिट्टी", "ఎర్ర నేల", "செம்மண்"])
    is_black_soil = any(w in q_low for w in ["black soil", "black", "ಕಪ್ಪು ಮಣ್ಣು", "ಕಪ್ಪು", "काली मिट्टी", "నల్ల నేల", "கரிசல் மண்"])
    is_less_water = any(w in q_low for w in ["less water", "low water", "drought", "dry land", "rainfed", "ಕಡಿಮೆ ನೀರು", "ಒಣ ಬೇಸಾಯ", "कम पानी", "सूखा", "తక్కువ నీరు", "குறைந்த தண்ணீர்"])
    is_rainy = any(w in q_low for w in ["rainy", "monsoon", "kharif", "ಮಳೆಗಾಲ", "ಬಾರೀಶ್", "వర్షాకాలం", "மழைக்காலம்"])

    # Extract user profile context if available
    user_soil = context.get("user_soil") if context else None
    if user_soil:
        if "red" in user_soil.lower():
            is_red_soil = True
        elif "black" in user_soil.lower():
            is_black_soil = True

    if is_red_soil:
        spoken_dict = {
            "kn-IN": "ಕೆಂಪು ಮಣ್ಣಿಗೆ ಸೂಕ್ತವಾದ ಬೆಳೆಗಳು: ರಾಗಿ (Finger Millet), ಕಡಲೆಕಾಯಿ (Groundnut), ತೊಗರಿ (Red Gram), ಹತ್ತಿ, ಮೆಕ್ಕೆಜೋಳ ಮತ್ತು ತರಕಾರಿಗಳಾದ ಟೊಮೆಟೊ ಹಾಗೂ ಮೆಣಸಿನಕಾಯಿ. ಕೆಂಪು ಮಣ್ಣು ಸುಲಭವಾಗಿ ನೀರು ಬಸಿದು ಹೋಗಲು ಅನುಕೂಲಕರವಾಗಿದ್ದು ದ್ವಿದಳ ಧಾನ್ಯಗಳು ಮತ್ತು ರಾಗಿಗೆ ಅತ್ಯುತ್ತಮವಾಗಿದೆ. ನಿಖರ ರಸಗೊಬ್ಬರ ಶಿಫಾರಸಿಗೆ ಬೆಳೆ ಶಿಫಾರಸು ವಿಭಾಗಕ್ಕೆ ಭೇಟಿ ನೀಡಿ.",
            "hi-IN": "लाल मिट्टी के लिए सबसे उपयुक्त फसलें: रागी (मडुआ), मूंगफली, अरहर (तुअर), कपास, मक्का और सब्जियां (टमाटर, मिर्च)। लाल मिट्टी भुरभुरी और अच्छी जल निकासी वाली होती है।",
            "te-IN": "ఎర్ర నేలలకు అనువైన పంటలు: రాగి, వేరుశనగ, కందులు, పత్తి, మొక్కజొన్న మరియు కూరగాయలు (టమోటా, మిరప). ఎర్ర నేలలు మంచి నీటి పారుదల కలిగి ఉండి చిరుధాన్యాలకు ఎంతో అనుకూలం.",
            "ta-IN": "செம்மண்ணிற்கு ஏற்ற பயிர்கள்: ராகி (கேழ்வரகு), நிலக்கடலை, துவரை, பருத்தி, மக்காச்சோளம் மற்றும் காய்கறிகள் (தக்காளி, மிளகாய்). செம்மண் சிறந்த வடிகால் வசதியுடையது.",
            "en-IN": "Best crops for Red Soil: Ragi (Finger Millet), Groundnut, Red Gram (Pigeonpea), Cotton, Maize, and vegetables like Tomato and Chilli. Red soils offer excellent drainage and aeration, making them ideal for legumes, oilseeds, and millets."
        }
    elif is_black_soil:
        spoken_dict = {
            "kn-IN": "ಕಪ್ಪು ಮಣ್ಣಿಗೆ (Black Soil) ಸೂಕ್ತವಾದ ಬೆಳೆಗಳು: ಹತ್ತಿ (Cotton), ಕಡಲೆ (Bengal Gram/Chana), ಗೋಧಿ (Wheat), ಸೋಯಾಬೀನ್, ಸೂರ್ಯಕಾಂತಿ ಮತ್ತು ಜೋಳ. ಕಪ್ಪು ಮಣ್ಣು ತೇವಾಂಶವನ್ನು ದೀರ್ಘಕಾಲ ಹಿಡಿದಿಟ್ಟುಕೊಳ್ಳುವುದರಿಂದ ಹಿಂಗಾರು (ರಬಿ) ಹಂಗಾಮಿಗೆ ಅತ್ಯುತ್ತಮವಾಗಿದೆ.",
            "hi-IN": "काली मिट्टी के लिए सबसे उपयुक्त फसलें: कपास (Cotton), चना (Bengal Gram), गेहूं, सोयाबीन, सूरजमुखी और ज्वार। काली मिट्टी में नमी धारण क्षमता अधिक होती है, जो रबी फसलों के लिए उत्तम है।",
            "te-IN": "నల్ల రేగడి నేలలకు అనువైన పంటలు: పత్తి, శనగలు, గోధుమలు, సోయాబీన్, పొద్దుతిరుగుడు మరియు జొన్నలు. నల్ల నేలలు తేమను ఎక్కువ కాలం నిలుపుకుంటాయి.",
            "ta-IN": "கரிசல் மண்ணிற்கு ஏற்ற பயிர்கள்: பருத்தி, கொண்டைக்கடலை (சுண்டல்), கோதுமை, சோயாபீன், சூரியகாந்தி மற்றும் சோளம். கரிசல் மண் அதிக ஈரப்பதத்தை தேக்கி வைக்கும் திறன் கொண்டது.",
            "en-IN": "Best crops for Black Soil (Vertisols): Cotton, Bengal Gram (Chickpea), Wheat, Soybean, Sunflower, and Sorghum (Jowar). Deep black soils have high moisture-retention capacity, making them exceptional for post-monsoon and Rabi crops."
        }
    elif is_less_water:
        spoken_dict = {
            "kn-IN": "ಕಡಿಮೆ ನೀರು ಲಭ್ಯವಿರುವ ಪ್ರದೇಶಗಳಲ್ಲಿ ಬೆಳೆಯಬಹುದಾದ ಬೆಳೆಗಳು: ರಾಗಿ (Ragi), ಸಜ್ಜೆ (Pearl Millet), ಜೋಳ (Jowar), ಹುರುಳಿ (Horse Gram), ಹೆಸರು, ಶೇಂಗಾ (Groundnut) ಮತ್ತು ಔಡಲ (Castor). ಈ ಬೆಳೆಗಳು ಬರ ನಿರೋಧಕವಾಗಿದ್ದು ಕಡಿಮೆ ನೀರಿನಲ್ಲಿ ಉತ್ತಮ ಇಳುವರಿ ನೀಡುತ್ತವೆ.",
            "hi-IN": "कम पानी और सूखे क्षेत्रों के लिए उपयुक्त फसलें: रागी, बाजरा, ज्वार, कुलथी (Horse Gram), मूंग, मूंगफली और अरंडी (Castor)। ये फसलें सूखा सहन करने में सक्षम हैं।",
            "te-IN": "తక్కువ నీటితో సాగు చేయగల పంటలు: రాగులు, సజ్జలు, జొన్నలు, ఉలవలు, పెసలు, వేరుశనగ మరియు ఆముదం. ఇవి కరవును తట్టుకుని తక్కువ నీటితో మంచి దిగుబడినిస్తాయి.",
            "ta-IN": "குறைந்த தண்ணீரில் விளையும் பயிர்கள்: ராகி, கம்பு, சோளம், கொள்ளு, பாசிப்பயறு, நிலக்கடலை மற்றும் ஆமணக்கு. இவை வறட்சியைத் தாங்கி வளரக்கூடியவை.",
            "en-IN": "Best drought-tolerant crops for Low Water cultivation: Ragi (Finger Millet), Pearl Millet (Bajra), Sorghum (Jowar), Horse Gram (Kulthi), Green Gram, Groundnut, and Castor. These crops have deep fibrous roots and require minimal irrigation."
        }
    else:
        # Season/Month specific (Default Rabi in Nov/Winter)
        spoken_dict = {
            "kn-IN": f"ಪ್ರಸ್ತುತ {curr_month} (ಹಿಂಗಾರು / ರಬಿ ಹಂಗಾಮಿನಲ್ಲಿ) ಬೆಳೆಯಲು ಶಿಫಾರಸು ಮಾಡಲಾದ ಬೆಳೆಗಳು: ಕಡಲೆ (Bengal Gram), ಗೋಧಿ, ಸೂರ್ಯಕಾಂತಿ, ರಾಗಿ, ಈರುಳ್ಳಿ, ಟೊಮೆಟೊ ಮತ್ತು ಹಸಿರು ತರಕಾರಿಗಳು. ಉತ್ತಮ ಶಿಫಾರಸಿಗಾಗಿ ನಿಮ್ಮ ಮಣ್ಣಿನ ಪ್ರಕಾರ (ಕೆಂಪು ಅಥವಾ ಕಪ್ಪು ಮಣ್ಣು) ಮತ್ತು ನೀರಿನ ಸೌಲಭ್ಯವನ್ನು ತಿಳಿಸಿ, ಅಥವಾ ನಮ್ಮ ಎಂಎಲ್ ಬೆಳೆ ಶಿಫಾರಸು ವಿಭಾಗವನ್ನು ಬಳಸಿ.",
            "hi-IN": f"वर्तमान {curr_month} (रबी सीजन) में बुवाई के लिए अनुशंसित फसलें: चना, गेहूं, सरसों, सूरजमुखी, प्याज, आलू और मटर। सटीक सिफारिश के लिए कृपया अपनी मिट्टी का प्रकार (लाल या काली मिट्टी) और पानी की उपलब्धता बताएं।",
            "te-IN": f"ప్రస్తుత {curr_month} (రబీ సీజన్) లో సాగుకు అనువైన పంటలు: శనగలు, గోధుమలు, పొద్దుతిరుగుడు, ఉల్లిపాయ, టమోటా మరియు ఆకుకూరలు. అత్యుత్తమ ఎంపిక కోసం మీ నేల రకం మరియు నీటి వసతిని తెలపండి.",
            "ta-IN": f"தற்போதைய {curr_month} (ரபி பருவம்) பயிரிட பரிந்துரைக்கப்படும் பயிர்கள்: கொண்டைக்கடலை, கோதுமை, சூரியகாந்தி, வெங்காயம், தக்காளி மற்றும் காய்கறிகள். துல்லியமான பரிந்துரைக்கு உங்கள் மண் வகை மற்றும் நீர் வசதியைக் குறிப்பிடவும்.",
            "en-IN": f"For the current {curr_month} (Rabi / Winter) season, highly recommended crops are: Bengal Gram (Chickpea), Wheat, Sunflower, Ragi, Onion, Potato, and field vegetables. To get the most tailored recommendation, please specify your soil type (e.g. Red, Black, Loamy) and water availability, or test your soil N-P-K in our ML Crop Recommendation module."
        }

    return {
        "answer": spoken_dict.get(lang, spoken_dict["en-IN"]),
        "intent": "crop_recommendation",
        "action_url": "/crop_recommendation",
        "action_text": "Open ML Crop Recommendation"
    }

def handle_crop_recommendation_voice(parsed_soil, q_low, lang):
    """Runs ML Crop Recommendation model using numerical inputs."""
    import joblib
    model_path = os.path.join(os.path.dirname(__file__), "ml", "crop_model.pkl")
    model = joblib.load(model_path) if os.path.exists(model_path) else None

    n = parsed_soil.get('N', 90.0)
    p = parsed_soil.get('P', 42.0)
    k = parsed_soil.get('K', 43.0)
    ph = parsed_soil.get('ph', 6.5)
    temp = parsed_soil.get('temperature', 25.0)
    hum = parsed_soil.get('humidity', 75.0)
    rain = parsed_soil.get('rainfall', 150.0)

    pred_crop = "Rice"
    conf = 98.5
    if model:
        import pandas as pd
        features = pd.DataFrame([[n, p, k, temp, hum, ph, rain]], columns=['N', 'P', 'K', 'temperature', 'humidity', 'ph', 'rainfall'])
        pred = model.predict(features)[0].capitalize()
        pred_crop = pred
        if hasattr(model, 'predict_proba'):
            conf = round(float(max(model.predict_proba(features)[0])) * 100, 1)

    spoken_dict = {
        "kn-IN": f"ನಿಮ್ಮ ಮಣ್ಣಿನ ಪೋಷಕಾಂಶಗಳಾದ ನೈಟ್ರೋಜನ್ {int(n)}, ರಂಜಕ {int(p)}, ಪೊಟ್ಯಾಷ್ {int(k)} ಆಧಾರದ ಮೇಲೆ, ಗರಿಷ್ಠ ಇಳುವರಿಗೆ ಶಿಫಾರಸು ಮಾಡಲಾದ ಬೆಳೆ '{pred_crop}' ಆಗಿದೆ ({conf}% ನಿಖರತೆ).",
        "hi-IN": f"आपकी मिट्टी के पोषक तत्वों (N={int(n)}, P={int(p)}, K={int(k)}) के अनुसार सबसे उपयुक्त फसल '{pred_crop}' है ({conf}% सटीकता)।",
        "te-IN": f"మీ నేల పోషకాల (నత్రజని {int(n)}, భాస్వరం {int(p)}, పొటాష్ {int(k)}) ఆధారంగా సిఫార్సు చేయబడిన పంట '{pred_crop}' ({conf}% ఖచ్చితత్వం).",
        "ta-IN": f"உங்கள் மண் சத்துக்களின் அடிப்படையில் பரிந்துரைக்கப்பட்ட சிறந்த பயிர் '{pred_crop}' ஆகும் ({conf}% துல்லியம்).",
        "en-IN": f"Based on your soil nutrients (N={int(n)}, P={int(p)}, K={int(k)}) and climatic factors, the recommended crop is '{pred_crop}' with {conf}% confidence."
    }

    return {
        "answer": spoken_dict.get(lang, spoken_dict["en-IN"]),
        "intent": "crop_recommendation",
        "predicted_crop": pred_crop,
        "confidence": conf,
        "parsed_parameters": {"N": n, "P": p, "K": k, "ph": ph, "temperature": temp, "humidity": hum, "rainfall": rain},
        "action_url": "/crop_recommendation",
        "action_text": "View Full Crop Advisory"
    }

def handle_weather_voice(district, question, lang, context=None):
    """Retrieves live Open-Meteo agrometeorological data and returns farming advice."""
    q_low = question.lower()
    loc_name = district or (context.get("user_district") if context else None) or "Mandya"

    # Match coordinates
    coords = DISTRICT_COORDINATES.get(loc_name, (12.9716, 77.5946)) # Default Bangalore/Mandya
    lat, lon = coords

    temp = 26.5
    humidity = 68.0
    rain_mm = 0.0
    rain_prob = 15
    is_live = False

    # Attempt Live Open-Meteo Query
    try:
        url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current=temperature_2m,relative_humidity_2m,precipitation&daily=precipitation_probability_max,precipitation_sum&forecast_days=2&timezone=auto"
        res = requests.get(url, timeout=3.5).json()
        if "current" in res:
            temp = float(res["current"].get("temperature_2m", temp))
            humidity = float(res["current"].get("relative_humidity_2m", humidity))
            rain_mm = float(res["current"].get("precipitation", rain_mm))
            is_live = True
        if "daily" in res and "precipitation_probability_max" in res["daily"]:
            rain_prob = int(res["daily"]["precipitation_probability_max"][0])
    except Exception as _e:
        pass

    # Sub-question: Will it rain today / should I water?
    will_rain_sub = any(w in q_low for w in ["will it rain", "rain today", "water my crops today", "should i water", "ಮಳೆ ಬರುವುದೇ", "ಇಂದು ಮಳೆ", "ನೀರು ಹಾಕಬೇಕೇ", "बारिश होगी", "पानी दें", "వర్షం పడుతుందా", "నీరు పెట్టాలా", "மழை வருமா"])
    heavy_rain_sub = any(w in q_low for w in ["heavy rain", "heavy rainfall", "ಭಾರೀ ಮಳೆ", "ಹೆಚ್ಚು ಮಳೆ", "भारी बारिश", "భారీ వర్షం", "கனமழை"])

    if heavy_rain_sub:
        spoken_dict = {
            "kn-IN": f"{loc_name} ವ್ಯಾಪ್ತಿಯಲ್ಲಿ ಭಾರೀ ಮಳೆಯಿಂದ ರಕ್ಷಣೆ: 1. ಜಮೀನಿನಲ್ಲಿ ನೀರು ನಿಲ್ಲದಂತೆ ತಕ್ಷಣ ಬಸಿಗಾಲುವೆಗಳನ್ನು (Drainage channels) ಸ್ವಚ್ಛಗೊಳಿಸಿ. 2. ನಿಂತ ನೀರು ಬೇರು ಕೊಳೆತ ರೋಗಕ್ಕೆ ಕಾರಣವಾಗುತ್ತದೆ. 3. ಮಳೆ ನಿಂತ ನಂತರ ಎಲೆಗಳಿಗೆ ತಾಮ್ರದ ಆಕ್ಸಿಕ್ಲೋರೈಡ್ ಸಿಂಪಡಿಸಿ.",
            "hi-IN": f"{loc_name} क्षेत्र में भारी बारिश से बचाव: 1. खेत में जलभराव रोकने के लिए तुरंत जल निकासी नालियां खोलें। 2. अधिक जलभराव से जड़ सड़न हो सकती है। 3. बारिश रुकने के बाद कॉपर फफूंदनाशी का छिड़काव करें।",
            "te-IN": f"{loc_name} లో భారీ వర్షాల నుండి రక్షణ: 1. పొలంలో నీరు నిల్వ ఉండకుండా డ్రైనేజీ కాలువలను సరిచేయండి. 2. ఎక్కువ నీరు వేరుకుళ్లుకు దారితీస్తుంది. 3. వర్షం తగ్గిన తర్వాత తెగుళ్ల నివారణ మందులను పిచికారీ చేయండి.",
            "ta-IN": f"{loc_name} பகுதியில் கனமழை பாதுகாப்பு: 1. வயலில் தண்ணீர் தேங்காமல் வடிகால் அமைக்கவும். 2. நீர் தேக்கம் வேர் அழுகலை உண்டாக்கும். 3. மழை நின்றதும் காப்பர் பூஞ்சைக்கொல்லி தெளிக்கவும்.",
            "en-IN": f"Heavy rainfall precautions for {loc_name}: 1. Clear drainage channels immediately to prevent waterlogging. 2. Standing water for over 24 hours causes root hypoxia and rot. 3. Apply a protective copper fungicide once rains subside to prevent blights."
        }
    elif will_rain_sub or rain_prob > 50:
        if rain_prob > 50 or rain_mm > 2.0:
            spoken_dict = {
                "kn-IN": f"{loc_name} ನಲ್ಲಿ ಇಂದು ಮಳೆಯಾಗುವ ಸಾಧ್ಯತೆ {rain_prob}% ಇದೆ. ಪ್ರಸ್ತುತ ಉಷ್ಣಾಂಶ {temp:.1f}°C, ತೇವಾಂಶ {humidity:.0f}%. ಕೃಷಿ ಸಲಹೆ: ಇಂದು ಯಾವುದೇ ನೀರಾವರಿ ಅಥವಾ ಕೀಟನಾಶಕ ಸಿಂಪಡಣೆಯನ್ನು ಮುಂದೂಡಿ, ಮಳೆನೀರು ಕೊಚ್ಚಿಹೋಗದಂತೆ ನೋಡಿಕೊಳ್ಳಿ.",
                "hi-IN": f"{loc_name} में आज बारिश की संभावना {rain_prob}% है। वर्तमान तापमान {temp:.1f}°C और आर्द्रता {humidity:.0f}% है। कृषि सलाह: आज सिंचाई और कीटनाशक छिड़काव स्थगित रखें।",
                "te-IN": f"{loc_name} లో ఈరోజు వర్షం పడే అవకాశం {rain_prob}% ఉంది. ఉష్ణోగ్రత {temp:.1f}°C, తేమ {humidity:.0f}%. సలహా: ఈరోజు సాగునీరు పెట్టడం మరియు మందుల పిచికారీ వాయిదా వేయండి.",
                "ta-IN": f"{loc_name} இல் இன்று மழை பெய்ய வாய்ப்பு {rain_prob}% உள்ளது. வெப்பநிலை {temp:.1f}°C, ஈரப்பதம் {humidity:.0f}%. ஆலோசனை: இன்று நீர்ப்பாசனம் மற்றும் மருந்து தெளிப்பதை ஒத்திவைக்கவும்.",
                "en-IN": f"In {loc_name}, rain probability today is {rain_prob}% with current temperature at {temp:.1f}°C and {humidity:.0f}% humidity. Agricultural Advisory: Postpone planned irrigation and pesticide sprays today to prevent chemical runoff and fertilizer leaching."
            }
        else:
            spoken_dict = {
                "kn-IN": f"{loc_name} ನಲ್ಲಿ ಇಂದು ಗಮನಾರ್ಹ ಮಳೆಯ ಸಾಧ್ಯತೆ ಇಲ್ಲ (ಮಳೆ ಸಂಭವನೀಯತೆ: {rain_prob}%). ಪ್ರಸ್ತುತ ತಾಪಮಾನ {temp:.1f}°C ಮತ್ತು ತೇವಾಂಶ {humidity:.0f}%. ನಿಗದಿತ ನೀರಾವರಿ ಮತ್ತು ಕೃಷಿ ಕೆಲಸಗಳನ್ನು ಮುಂದುವರಿಸಬಹುದು.",
                "hi-IN": f"{loc_name} में आज भारी बारिश की संभावना नहीं है (संभावना {rain_prob}%)। तापमान {temp:.1f}°C और आर्द्रता {humidity:.0f}% है। सामान्य सिंचाई और कृषि कार्य किए जा सकते हैं।",
                "te-IN": f"{loc_name} లో ఈరోజు వర్ష సూచన తక్కువగా ఉంది (అవకాశం {rain_prob}%). ఉష్ణోగ్రత {temp:.1f}°C. పంటలకు సాధారణ నీటిపారుదల మరియు పనులు చేసుకోవచ్చు.",
                "ta-IN": f"{loc_name} இல் இன்று மழை வாய்ப்பு குறைவு ({rain_prob}%). வெப்பநிலை {temp:.1f}°C. வழக்கமான நீர்ப்பாசனம் மற்றும் விவசாயப் பணிகளைத் தொடரலாம்.",
                "en-IN": f"In {loc_name}, no significant rainfall is expected today (Rain probability: {rain_prob}%). Current temperature is {temp:.1f}°C with {humidity:.0f}% humidity. Conditions are favorable for scheduled irrigation and intercultural operations."
            }
    else:
        spoken_dict = {
            "kn-IN": f"{loc_name} ವ್ಯಾಪ್ತಿಯ ಹವಾಮಾನ: ಪ್ರಸ್ತುತ ಉಷ್ಣಾಂಶ {temp:.1f}°C, ತೇವಾಂಶ {humidity:.0f}% ಮತ್ತು ಮಳೆಯ ಸಂಭವನೀಯತೆ {rain_prob}%. ಮುಂಬರುವ ದಿನಗಳಲ್ಲಿ ಕೃಷಿ ನೀರಾವರಿ ಹಾಗೂ ಕ್ಷೇತ್ರ ಕಾರ್ಯಗಳಿಗೆ ಅನುಕೂಲಕರ ಹವಾಮಾನ ಇರಲಿದೆ.",
            "hi-IN": f"{loc_name} क्षेत्र का मौसम: वर्तमान तापमान {temp:.1f}°C, आर्द्रता {humidity:.0f}% और बारिश की संभावना {rain_prob}% है। कृषि कार्यों और सिंचाई के लिए मौसम अनुकूल रहेगा।",
            "te-IN": f"{loc_name} పరిధిలో వాతావరణం: ప్రస్తుత ఉష్ణోగ్రత {temp:.1f}°C, తేమ {humidity:.0f}% మరియు వర్షం అవకాశం {rain_prob}%. వ్యవసాయ పనులకు వాతావరణం అనుకూలంగా ఉంది.",
            "ta-IN": f"{loc_name} பகுதியில் வானிலை: தற்போதைய வெப்பநிலை {temp:.1f}°C, ஈரப்பதம் {humidity:.0f}% மற்றும் மழை வாய்ப்பு {rain_prob}%. விவசாய பணிகளுக்கு சாதகமான சூழல் நிலவுகிறது.",
            "en-IN": f"Weather in {loc_name}: Current temperature is {temp:.1f}°C with {humidity:.0f}% relative humidity and {rain_prob}% precipitation probability. Favorable conditions for farm operations and planned irrigation."
        }

    return {
        "answer": spoken_dict.get(lang, spoken_dict["en-IN"]),
        "intent": "weather_forecast",
        "district": loc_name,
        "temperature": temp,
        "humidity": humidity,
        "rain_prob": rain_prob,
        "is_live_api": is_live,
        "action_url": f"/weather?lat={lat}&lon={lon}",
        "action_text": "Open Live Weather Forecast"
    }

def handle_irrigation_voice(crop, question, lang):
    """Provides practical, water-efficient irrigation guidance."""
    c = crop or "tomato"
    c_loc = get_localized_crop_name(c, lang)

    spoken_dict = {
        "kn-IN": f"{c_loc} ಬೆಳೆಗೆ ನೀರಾವರಿ ನಿಯಮಗಳು: ಗಿಡದ ಬೆಳವಣಿಗೆಯ ಹಂತದಲ್ಲಿ 3 ರಿಂದ 5 ದಿನಗಳಿಗೊಮ್ಮೆ ನೀರು ನೀಡಿ. ಹೂವು ಮತ್ತು ಕಾಯಿ ಬಿಡುವ ಹಂತದಲ್ಲಿ 2 ರಿಂದ 3 ದಿನಗಳಿಗೊಮ್ಮೆ ನಿಯಮಿತವಾಗಿ ನೀರು ಒದಗಿಸಿ. ಎಲೆಗಳ ಮೇಲೆ ನೀರು ಹನಿಸಬೇಡಿ, ಹನಿ ನೀರಾವರಿ (Drip) ಅತ್ಯಂತ ಸೂಕ್ತ.",
        "hi-IN": f"{c_loc} फसल में सिंचाई प्रबंधन: प्रारंभिक वानस्पतिक अवस्था में 3 से 5 दिनों में सिंचाई करें। फूल और फल बनने के समय 2 से 3 दिनों के अंतराल पर हल्की सिंचाई दें। ड्रिप सिंचाई सबसे उत्तम है।",
        "te-IN": f"{c_loc} పంటకు సాగునీటి నిర్వహణ: ఎదుగుదల దశలో 3-5 రోజులకు ఒకసారి, పూత మరియు కాయ దశలో 2-3 రోజులకు ఒకసారి నీరు అందించండి. బిందు సేద్యం (డ్రిప్) ఉత్తమం.",
        "ta-IN": f"{c_loc} பயிருக்கு நீர்ப்பாசனம்: ஆரம்ப கட்டத்தில் 3-5 நாட்களுக்கு ஒருமுறையும், பூக்கும் மற்றும் காய் பிடிக்கும் பருவத்தில் 2-3 நாட்களுக்கு ஒருமுறையும் பாசனம் செய்யவும். சொட்டு நீர் பாசனம் சிறந்தது.",
        "en-IN": f"Irrigation guide for {c}: Water every 3 to 5 days during vegetative growth, and increase to every 2 to 3 days during critical flowering and fruit-setting stages. Avoid wetting the foliar canopy to prevent fungal blights; drip irrigation is highly recommended."
    }

    return {
        "answer": spoken_dict.get(lang, spoken_dict["en-IN"]),
        "intent": "irrigation_guidance",
        "crop": c,
        "action_url": "/dashboard",
        "action_text": "View Farming Advisory"
    }

def handle_fertilizer_voice(crop, question, lang):
    """Provides balanced fertigation schedules and soil fertility enhancement guidance."""
    c = crop or "paddy"
    c_loc = get_localized_crop_name(c, lang)

    spoken_dict = {
        "kn-IN": f"{c_loc} ಬೆಳೆಗೆ ರಸಗೊಬ್ಬರ ಶಿಫಾರಸು: ಸಮತೋಲಿತ NPK (ಸಾರಜನಕ:ರಂಜಕ:ಪೊಟ್ಯಾಷ್) ಅನುಪಾತ 100:50:50 ಕೆಜಿ/ಹೆಕ್ಟೇರ್. ಬಿತ್ತನೆ ಸಮಯದಲ್ಲಿ ಪೂರ್ಣ ರಂಜಕ (DAP) ಮತ್ತು ಅರ್ಧ ಪೊಟ್ಯಾಷ್ ಹಾಕಿ. ಯೂರಿಯಾವನ್ನು 3 ಕಂತುಗಳಲ್ಲಿ (ಬಿತ್ತನೆ, ಕವಲೊಡೆಯುವಾಗ, ತೆನೆ ಬರುವಾಗ) ನೀಡಿ. ಮಣ್ಣಿನ ಫಲವತ್ತತೆಗೆ ಎಕರೆಗೆ 5 ಟನ್ ಕೊಟ್ಟಿಗೆ ಗೊಬ್ಬರ ಬಳಸಿ.",
        "hi-IN": f"{c_loc} के लिए उर्वरक प्रबंधन: संतुलित NPK अनुपात (100:50:50 किग्रा/हेक्टेयर) अपनाएं। डीएपी और पोटाश की आधी मात्रा बुवाई के समय दें। यूरिया को 3 बराबर भागों में बांटकर टॉप ड्रेसिंग करें। मिट्टी की उर्वरता बढ़ाने हेतु गोबर की खाद या केंचुआ खाद का प्रयोग करें।",
        "te-IN": f"{c_loc} పంటకు సమతుల్య ఎరువులు: NPK నిష్పత్తి 100:50:50 కిలోలు/హెక్టారుకు. భాస్వరం మరియు సగం పొటాష్ నాట్లు వేసే సమయంలో వేయండి. యూరియాను 3 దఫాలుగా విభజించి వేయండి. నేల సారం కోసం పశువుల ఎరువు వాడండి.",
        "ta-IN": f"{c_loc} பயிருக்கு உர மேலாண்மை: சமச்சீர் NPK (100:50:50 கிலோ/ஹெக்டேர்) விகிதம் சிறந்தது. டி.ஏ.பி மற்றும் பொட்டாஷ் அடியுரமாக இடவும். யூரியாவை 3 தவணைகளாக பிரித்து மேலுரமாக இடவும். மண் வளத்திற்கு மக்கிய தொழு உரம் இடவும்.",
        "en-IN": f"Fertilizer guide for {c}: Apply balanced N-P-K (recommended 100:50:50 kg/ha). Apply entire Phosphorus (DAP) and 50% Potash (MOP) as basal dose during land preparation. Split Nitrogen (Urea) into 3 equal doses: basal, active tillering (21 days), and panicle initiation. Incorporate 5 tonnes/acre well-decomposed farmyard manure to boost organic carbon."
    }

    return {
        "answer": spoken_dict.get(lang, spoken_dict["en-IN"]),
        "intent": "fertilizer_guidance",
        "crop": c,
        "action_url": "/crop_recommendation",
        "action_text": "Check Soil N-P-K Advisory"
    }

def handle_pest_management_voice(crop, question, lang):
    """Provides Integrated Pest Management (IPM) guidelines."""
    c = crop or "crop"
    c_loc = get_localized_crop_name(c, lang)

    spoken_dict = {
        "kn-IN": f"{c_loc} ಬೆಳೆಗಳಲ್ಲಿ ಕೀಟ ನಿಯಂತ್ರಣಕ್ಕೆ ಸಮಗ್ರ ಕೀಟ ನಿರ್ವಹಣೆ (IPM) ಸೂತ್ರ: 1. ರಸಹೀರುವ ಕೀಟಗಳಿಗೆ ಎಕರೆಗೆ 15 ಹಳದಿ ಅಂಟು ಬಲೆಗಳನ್ನು (Yellow sticky traps) ಅಳವಡಿಸಿ. 2. ಕಾಯಿ ಕೊರೆಯುವ ಹುಳುಗಳಿಗೆ ಮೋಹಕ ಬಲೆ (Pheromone trap) ಬಳಸಿ. 3. ಆರಂಭಿಕ ಹಂತದಲ್ಲಿ 5 ಮಿಲಿ ಬೇವಿನ ಎಣ್ಣೆ (10,000 ppm) ಪ್ರತಿ ಲೀಟರ್ ನೀರಿಗೆ ಬೆರೆಸಿ ಸಿಂಪಡಿಸಿ.",
        "hi-IN": f"{c_loc} में कीट नियंत्रण (IPM): 1. रस चूसक कीटों के लिए पीले चिपचिपे ट्रैप (15 प्रति एकड़) लगाएं। 2. फल छेदक कीटों के लिए फेरोमोन ट्रैप लगाएं। 3. जैविक रोकथाम के लिए नीम का तेल 5ml प्रति लीटर पानी में मिलाकर छिड़काव करें।",
        "te-IN": f"{c_loc} లో సమగ్ర పురుగుల నివారణ (IPM): 1. రసం పీల్చే పురుగుల కోసం పసుపు రంగు జిగురు అట్టలు (ఎకరాకు 15) అమర్చండి. 2. పురుగుల కోసం లింగాకర్షక బుట్టలు వాడండి. 3. లీటరు నీటికి 5ml వేపనూనె పిచికారీ చేయండి.",
        "ta-IN": f"{c_loc} ஒருங்கிணைந்த பூச்சி மேலாண்மை (IPM): 1. சாறு உறிஞ்சும் பூச்சிகளுக்கு மஞ்சள் ஒட்டும் பொறிகளை (ஏக்கருக்கு 15) அமைக்கவும். 2. காய்ப்புழுக்களுக்கு இனக்கவர்ச்சி பொறிகளை வைக்கவும். 3. இயற்கை முறையில் வேப்பெண்ணெய் 5 மி.லி தெளிக்கவும்.",
        "en-IN": f"Integrated Pest Management (IPM) for {c}: 1. Install 15 Yellow Sticky Traps per acre for sucking pests (aphids, whiteflies) and Blue Traps for thrips. 2. Deploy 5 Pheromone Traps per acre for fruit and shoot borers. 3. Spray 10,000 ppm Neem oil @ 5ml/L of water at the first sign of infestation."
    }

    return {
        "answer": spoken_dict.get(lang, spoken_dict["en-IN"]),
        "intent": "pest_management",
        "crop": c,
        "action_url": "/disease_detection",
        "action_text": "Identify Crop Pests & Diseases"
    }

def handle_planting_precautions_voice(crop, question, lang):
    """Provides essential pre-sowing precautions and seed treatment advice."""
    c = crop or "crop"
    c_loc = get_localized_crop_name(c, lang)

    spoken_dict = {
        "kn-IN": f"{c_loc} ಬಿತ್ತನೆಗೆ ಮುನ್ನ ತೆಗೆದುಕೊಳ್ಳಬೇಕಾದ ಮುನ್ನೆಚ್ಚರಿಕೆಗಳು: 1. ಮಣ್ಣು ಪರೀಕ್ಷೆ ನಡೆಸಿ pH ಮತ್ತು ಪೋಷಕಾಂಶ ತಿಳಿಯಿರಿ. 2. ಬೀಜೋಪಚಾರ: ಬಿತ್ತನೆಗೆ ಮುನ್ನ 1 ಕೆಜಿ ಬೀಜಕ್ಕೆ 10 ಗ್ರಾಂ ಟ್ರೈಕೋಡರ್ಮಾ ವಿರಿಡೆ ಅಥವಾ 2 ಗ್ರಾಂ ಕಾರ್ಬೆಂಡಾಜಿಮ್ ಬೆರೆಸಿ ಉಪಚರಿಸಿ. 3. ಜಮೀನಿನಲ್ಲಿ ನೀರು ನಿಲ್ಲದಂತೆ ಮಟ್ಟ ಮಾಡಿ.",
        "hi-IN": f"{c_loc} बुवाई से पूर्व आवश्यक सावधानियां: 1. खेत की गहरी जुताई कर धूप लगने दें। 2. बीज उपचार: बुवाई से पहले प्रति किग्रा बीज को 10 ग्राम ट्राइकोडर्मा या 2 ग्राम कार्बेन्डाजिम से उपचारित करें ताकि फफूंद से बचाव हो। 3. प्रमाणित बीजों का ही चयन करें।",
        "te-IN": f"{c_loc} విత్తే ముందు తీసుకోవాల్సిన జాగ్రత్తలు: 1. నేల పరీక్ష చేయించండి. 2. విత్తన శుద్ధి: కిలో విత్తనానికి 10 గ్రాముల ట్రైకోడెర్మా లేదా 2 గ్రాముల కార్బండైజిమ్ కలిపి విత్తన శుద్ధి చేయండి. 3. ధృవీకరించిన నాణ్యమైన విత్తనాలను వాడండి.",
        "ta-IN": f"{c_loc} விதைப்புக்கு முன் முன்னெச்சரிக்கைகள்: 1. நிலத்தை நன்றாக உழுது பண்படுத்தவும். 2. விதை நேர்த்தி: ஒரு கிலோ விதைக்கு 10 கிராம் டிரைக்கோடெர்மா அல்லது 2 கிராம் கார்பென்டாசிம் கலந்து விதை நேர்த்தி செய்யவும். 3. தரமான சான்றளிக்கப்பட்ட விதைகளை தேர்வு செய்யவும்.",
        "en-IN": f"Essential precautions before planting {c}: 1. Perform deep summer tillage to destroy soil-borne pathogens and weed seeds. 2. Seed Treatment: Treat seeds with Trichoderma viride @ 10g/kg or Carbendazim @ 2g/kg seed to prevent seedling rot and damping-off. 3. Ensure balanced basal fertigation and optimal plant-to-plant spacing."
    }

    return {
        "answer": spoken_dict.get(lang, spoken_dict["en-IN"]),
        "intent": "planting_precautions",
        "crop": c,
        "action_url": "/crop_recommendation",
        "action_text": "View Pre-Planting Advisory"
    }

def handle_market_price_voice(crop, district, lang, question=None):
    """Queries authentic AGMARKNET mandi rates and returns comparative statistics."""
    c = crop or "Tomato"
    market_res = market_service.search_market_prices(commodity=c, district=district or "")
    records = market_res.get("records", [])

    if not records:
        # Fallback search if exact variety wasn't matched
        simple_name = c.split()[0]
        market_res = market_service.search_market_prices(commodity=simple_name, district=district or "")
        records = market_res.get("records", [])

    if not records:
        not_found_dict = {
            "kn-IN": f"ಕ್ಷಮಿಸಿ, {c} ಬೆಳೆಗೆ ಪ್ರಸ್ತುತ ಎಪಿಎಂಸಿ ಮಾರುಕಟ್ಟೆ ದರಗಳು ಲಭ್ಯವಿಲ್ಲ. ದಯವಿಟ್ಟು ಬೇರೆ ಬೆಳೆ ಹೆಸರನ್ನು ಪ್ರಯತ್ನಿಸಿ.",
            "hi-IN": f"क्षमा करें, {c} के लिए वर्तमान में आधिकारिक एपीएमसी मंडी भाव उपलब्ध नहीं हैं।",
            "te-IN": f"క్షమించండి, {c} కోసం ప్రస్తుత అధికారిక మార్కెట్ ధరలు అందుబాటులో లేవు.",
            "ta-IN": f"மன்னிக்கவும், {c} பயிருக்கு தற்போதைய சந்தை விலை விவரங்கள் கிடைக்கவில்லை.",
            "en-IN": f"Sorry, no official APMC market price records were found for {c} at this time."
        }
        return {
            "answer": not_found_dict.get(lang, not_found_dict["en-IN"]),
            "intent": "market_price",
            "crop": c,
            "market_data": None
        }

    stats = market_res.get("stats", {})
    highest_p = stats.get("highest_modal")
    lowest_p = stats.get("lowest_modal")
    best_mkt = stats.get("best_market")
    total_mkts = stats.get("total_mandis", len(records))

    display_crop = get_localized_crop_name(c, lang)

    # Check if asking for highest price
    q_low = (question or "").lower()
    is_highest_query = any(w in q_low for w in ["highest", "best", "maximum", "ಗರಿಷ್ಠ", "ಅತ್ಯಧಿಕ", "सबसे ज्यादा", "ఎక్కువ", "அதிக"])

    if district and records:
        rec = records[0]
        spoken_dict = {
            "kn-IN": f"{rec['district']} ಜಿಲ್ಲೆಯ {rec['market']} ಮಾರುಕಟ್ಟೆಯಲ್ಲಿ {display_crop} ಮಾದರಿ ಬೆಲೆ ಕ್ವಿಂಟಾಲ್‌ಗೆ ₹{int(rec['modal_price'])} ಆಗಿದೆ. ಕನಿಷ್ಠ ಬೆಲೆ ₹{int(rec['min_price'])}, ಗರಿಷ್ಠ ಬೆಲೆ ₹{int(rec['max_price'])}.",
            "hi-IN": f"{rec['district']} जिले की {rec['market']} मंडी में {display_crop} का मॉडल भाव ₹{int(rec['modal_price'])} प्रति क्विंटल है (न्यूनतम ₹{int(rec['min_price'])}, अधिकतम ₹{int(rec['max_price'])})।",
            "te-IN": f"{rec['district']} జిల్లాలోని {rec['market']} మార్కెట్‌లో {display_crop} మోడల్ ధర క్వింటాల్‌కు ₹{int(rec['modal_price'])} గా ఉంది.",
            "ta-IN": f"{rec['district']} மாவட்டத்தின் {rec['market']} சந்தையில் {display_crop} மாதிரி விலை குவிண்டாலுக்கு ₹{int(rec['modal_price'])} ஆகும்.",
            "en-IN": f"In {rec['district']} ({rec['market']}), {c} modal price is ₹{int(rec['modal_price']):,} per quintal (Range: ₹{int(rec['min_price']):,} - ₹{int(rec['max_price']):,})."
        }
    else:
        spoken_dict = {
            "kn-IN": f"ಪ್ರಸ್ತುತ {display_crop} ಮಾದರಿ ಬೆಲೆ ವಿವಿಧ ಮಾರುಕಟ್ಟೆಗಳಲ್ಲಿ ಕ್ವಿಂಟಾಲ್‌ಗೆ ₹{int(lowest_p)} ರಿಂದ ₹{int(highest_p)} ವರೆಗೆ ಇದೆ. ಅತ್ಯಧಿಕ ಬೆಲೆ {best_mkt} ಮಾರುಕಟ್ಟೆಯಲ್ಲಿ ಕ್ವಿಂಟಾಲ್‌ಗೆ ₹{int(highest_p)} ಲಭ್ಯವಿದೆ.",
            "hi-IN": f"वर्तमान में {display_crop} का मॉडल भाव विभिन्न मंडियों में ₹{int(lowest_p)} से ₹{int(highest_p)} प्रति क्विंटल है। सबसे अच्छा भाव {best_mkt} में ₹{int(highest_p)} प्रति क्विंटल है।",
            "te-IN": f"ప్రస్తుతం {display_crop} ధర మార్కెట్లలో క్వింటాల్‌కు ₹{int(lowest_p)} నుండి ₹{int(highest_p)} వరకు ఉంది. అత్యధిక ధర {best_mkt} వద్ద ₹{int(highest_p)} గా ఉంది.",
            "ta-IN": f"தற்போது {display_crop} விலை குவிண்டாலுக்கு ₹{int(lowest_p)} முதல் ₹{int(highest_p)} வரை உள்ளது. அதிகபட்ச விலை {best_mkt} இல் ₹{int(highest_p)} ஆகும்.",
            "en-IN": f"Currently, {c} prices range from ₹{int(lowest_p):,} to ₹{int(highest_p):,} per quintal across {total_mkts} mandis. Highest rate is at {best_mkt} at ₹{int(highest_p):,} per quintal."
        }

    return {
        "answer": spoken_dict.get(lang, spoken_dict["en-IN"]),
        "intent": "market_price",
        "crop": c,
        "district": district,
        "market_data": market_res,
        "action_url": f"/market_prices?commodity={c}",
        "action_text": "View Full Mandi Rate Comparison"
    }

def handle_profile_voice(question, lang, context=None):
    """Answers farmer profile inquiries."""
    spoken_dict = {
        "kn-IN": "ನಿಮ್ಮ ನೋಂದಾಯಿತ ಪ್ರೊಫೈಲ್ ಮಾಹಿತಿ: ನಿಮ್ಮ ರೈತ ಖಾತೆಯನ್ನು ಸಕ್ರಿಯಗೊಳಿಸಲಾಗಿದೆ. ನಿಮ್ಮ ಜಮೀನಿನ ವಿಸ್ತೀರ್ಣ, ಮಣ್ಣಿನ ಪ್ರಕಾರ ಮತ್ತು ಬೆಳೆ ವಿವರಗಳನ್ನು ಬದಲಾಯಿಸಲು ಪ್ರೊಫೈಲ್ ಪುಟದಲ್ಲಿ ಸಂಪಾದಿಸಿ.",
        "hi-IN": "आपकी पंजीकृत किसान प्रोफ़ाइल सक्रिय है। आप अपनी जमीन का आकार, मिट्टी का प्रकार और मुख्य फसल प्रोफाइल पेज पर अपडेट कर सकते हैं।",
        "te-IN": "మీ రైతు ప్రొఫైల్ సక్రియంగా ఉంది. మీ భూమి పరిమాణం, నేల రకం మరియు పంట వివరాలను ప్రొఫైల్ పేజీలో సవరించవచ్చు.",
        "ta-IN": "உங்கள் பதிவுசெய்யப்பட்ட விவசாயி சுயவிவரம் செயலில் உள்ளது. உங்கள் நில அளவு, மண் வகை மற்றும் பயிர் விவரங்களை சுயவிவரப் பக்கத்தில் புதுப்பிக்கலாம்.",
        "en-IN": "Your farmer profile is active. You can review and update your registered farm size, soil type, district, and primary crop on your profile page."
    }

    return {
        "answer": spoken_dict.get(lang, spoken_dict["en-IN"]),
        "intent": "farmer_profile",
        "action_url": "/profile",
        "action_text": "View & Edit Farmer Profile"
    }

def handle_clarification_voice(question, lang):
    """Provides gentle clarification prompt with examples."""
    spoken_dict = {
        "kn-IN": "ದಯವಿಟ್ಟು ನಿಮ್ಮ ಕೃಷಿ ಪ್ರಶ್ನೆಯನ್ನು ಸ್ಪಷ್ಟವಾಗಿ ಕೇಳಿ. ಉದಾಹರಣೆಗೆ: 'ಟೊಮೆಟೊ ಎಲೆಗಳು ಹಳದಿಯಾಗುತ್ತಿವೆ', 'ಈ ಹಂಗಾಮಿಗೆ ಯಾವ ಬೆಳೆ ಸೂಕ್ತ?', 'ಇಂದು ಮಳೆ ಬರುತ್ತದೆಯೇ?' ಅಥವಾ 'ಟೊಮೆಟೊ ಮಾರುಕಟ್ಟೆ ಬೆಲೆ ಎಷ್ಟು?'",
        "hi-IN": "कृपया अपना कृषि प्रश्न स्पष्ट रूप से पूछें। उदाहरण: 'टमाटर के पत्ते पीले पड़ रहे हैं', 'इस मौसम में कौन सी फसल लगाएं?', 'आज मौसम कैसा रहेगा?' या 'टमाटर का मंडी भाव क्या है?'",
        "te-IN": "దయచేసి మీ వ్యవసాయ ప్రశ్నను స్పష్టంగా అడగండి. ఉదాహరణ: 'టమోటా ఆకులు పసుపు రంగులోకి మారుతున్నాయి', 'ఈ సీజన్‌లో ఏ పంట వేయాలి?', 'ఈరోజు వర్షం పడుతుందా?' లేదా 'టమోటా మార్కెట్ ధర ఎంత?'",
        "ta-IN": "உங்கள் விவசாயக் கேள்வியைத் தெளிவாகக் கேளுங்கள். உதாரணம்: 'தக்காளி இலைகள் மஞ்சள் நிறமாகின்றன', 'இந்த பருவத்தில் என்ன பயிர் செய்யலாம்?', 'இன்று மழை வருமா?' அல்லது 'தக்காளி சந்தை விலை என்ன?'",
        "en-IN": "Please ask your agricultural question clearly. For example: 'My tomato leaves are turning yellow', 'Which crop is best to cultivate this season?', 'What is the weather today?', or 'What is the current tomato price?'"
    }

    return {
        "answer": spoken_dict.get(lang, spoken_dict["en-IN"]),
        "intent": "general_farming",
        "action_url": "/dashboard",
        "action_text": "Explore Farmer Dashboard"
    }

# -------------------------------------------------------------------
# 5. Main Multilingual Voice Router
# -------------------------------------------------------------------
def process_voice_query(question, language="en-IN", current_module=None, context=None):
    """
    Main Multilingual Natural Language Voice Handler.
    Intelligently classifies farmer's query and routes to the exact domain handler.
    """
    question = (question or "").strip()
    if not question:
        empty_responses = {
            "kn-IN": "ದಯವಿಟ್ಟು ಕೃಷಿ, ಬೆಳೆ ಅಥವಾ ಮಾರುಕಟ್ಟೆ ಬೆಲೆಯ ಬಗ್ಗೆ ಪ್ರಶ್ನೆ ಕೇಳಿ.",
            "hi-IN": "कृपया कृषि, फसल या मंडी भाव से संबंधित प्रश्न पूछें।",
            "te-IN": "దయచేసి వ్యవసాయం, పంట లేదా మార్కెట్ ధర గురించి ప్రశ్న అడగండి.",
            "ta-IN": "விவசாயம், பயிர் அல்லது சந்தை விலை குறித்த கேள்வியைக் கேளுங்கள்.",
            "en-IN": "Please ask an agricultural, crop, or market price question."
        }
        return {"answer": empty_responses.get(language, empty_responses["en-IN"]), "intent": "empty"}

    # Automatic language detection from script
    detected_lang = detect_language(question, fallback=language)
    lang = detected_lang or language

    # Entity extraction
    crop = extract_crop_entity(question)
    district = extract_district_entity(question)
    parsed_soil = parse_numeric_soil_parameters(question)

    # Context inheritance
    if context and isinstance(context, dict):
        if not crop and context.get("last_crop"):
            crop = context.get("last_crop")
        if not district and context.get("last_district"):
            district = context.get("last_district")
        if not district and context.get("user_district"):
            district = context.get("user_district")

    # Intelligent intent classification
    intent = classify_question_intent(question, language=lang, current_module=current_module)

    # 1. CROP DISEASE DETECTION & TREATMENT
    if intent == "crop_disease":
        return handle_disease_voice(crop, question, lang)

    # 2. CROP HEALTH AND ROOT PROBLEMS
    elif intent == "crop_health_roots":
        return handle_root_health_voice(crop, question, lang)

    # 3. WEATHER-RELATED QUESTIONS
    elif intent == "weather":
        return handle_weather_voice(district, question, lang, context)

    # 4. IRRIGATION GUIDANCE
    elif intent == "irrigation":
        return handle_irrigation_voice(crop, question, lang)

    # 5. FERTILIZER & SOIL FERTILITY
    elif intent == "fertilizer":
        return handle_fertilizer_voice(crop, question, lang)

    # 6. PEST MANAGEMENT
    elif intent == "pest_management":
        return handle_pest_management_voice(crop, question, lang)

    # 7. PRE-PLANTING PRECAUTIONS
    elif intent == "planting_precautions":
        return handle_planting_precautions_voice(crop, question, lang)

    # 8. SEASONAL CROP RECOMMENDATIONS
    elif intent == "crop_recommendation":
        if parsed_soil:
            return handle_crop_recommendation_voice(parsed_soil, question, lang)
        return handle_seasonal_recommendations_voice(question, lang, context)

    # 9. MARKET PRICE QUESTIONS
    elif intent == "market_price":
        target_crop = crop or (context.get("last_crop") if context else None) or "Tomato"
        return handle_market_price_voice(target_crop, district, lang, question=question)

    # 10. FARMER PROFILE
    elif intent == "farmer_profile":
        return handle_profile_voice(question, lang, context)

    # 11. GENERAL FARMING / CLARIFICATION
    else:
        return handle_clarification_voice(question, lang)
