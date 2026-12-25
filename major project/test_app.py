import sys
import io
import os
import unittest
from flask import session

# Ensure UTF-8 output on Windows
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import app
import db
import market_service
import voice_service
from ml.leaf_diagnosis import predict_crop_disease

class TestSmartCropAdvisorySystem(unittest.TestCase):

    def setUp(self):
        app.app.config['TESTING'] = True
        app.app.config['WTF_CSRF_ENABLED'] = False
        self.client = app.app.test_client()

    def test_01_database_connectivity_and_tables(self):
        """Test database connectivity, safe_init, and table presence."""
        conn, engine = db.get_connection()
        self.assertIsNotNone(conn)
        self.assertIn(engine, ["mysql", "sqlite"])
        conn.close()

        # Query users table
        users = db.query_db("SELECT COUNT(*) as count FROM users", one=True)
        self.assertIsNotNone(users)

        # Query market_price_cache table
        cache = db.query_db("SELECT COUNT(*) as count FROM market_price_cache", one=True)
        self.assertIsNotNone(cache)
        self.assertGreater(cache['count'], 0)
        print(f"✅ DB Test Passed: Connected via {engine}, market cache has {cache['count']} records.")

    def test_02_farmer_registration(self):
        """Test complete farmer registration with full details and dynamic columns."""
        # Clean test user if exists
        test_email = "testfarmer_vtu@example.com"
        db.query_db("DELETE FROM users WHERE LOWER(email) = LOWER(%s)", (test_email,), commit=True)

        # Valid registration submission with both primary and alias field names
        reg_data = {
            "full_name": "Basavaraj Gowda",
            "name": "Basavaraj Gowda",
            "username": "basavaraj_g",
            "email": test_email,
            "mobile_number": "9876543210",
            "phone": "9876543210",
            "state": "Karnataka",
            "district": "Mandya",
            "village": "Maddur Taluk",
            "farm_size": "4.5 Acres",
            "soil_type": "Red Sandy Loam",
            "primary_crop": "Paddy",
            "password": "FarmerPassword@123",
            "confirm_password": "FarmerPassword@123"
        }
        resp = self.client.post('/register', data=reg_data, follow_redirects=True)
        self.assertEqual(resp.status_code, 200)

        # Verify user is stored in DB with hashed password
        user = db.query_db("SELECT * FROM users WHERE LOWER(email) = LOWER(%s)", (test_email,), one=True)
        self.assertIsNotNone(user)
        self.assertEqual(user.get('full_name') or user.get('name'), "Basavaraj Gowda")
        self.assertEqual(user['district'], "Mandya")
        self.assertTrue(user['password'].startswith("pbkdf2:") or user['password'].startswith("scrypt:"))
        print("✅ Farmer Registration Passed: Successfully registered and hashed password.")

    def test_02b_india_geography_apis(self):
        """Test India-wide 28 States, 8 UTs, and district APIs."""
        # Test /api/states
        resp_states = self.client.get('/api/states')
        self.assertEqual(resp_states.status_code, 200)
        data_states = resp_states.get_json()
        self.assertEqual(len(data_states['States']), 28)
        self.assertEqual(len(data_states['Union Territories']), 8)
        self.assertIn("Karnataka", data_states['States'])
        self.assertIn("Delhi", data_states['Union Territories'])

        # Test /api/districts for Karnataka
        resp_dist = self.client.get('/api/districts?state=Karnataka')
        self.assertEqual(resp_dist.status_code, 200)
        data_dist = resp_dist.get_json()
        self.assertGreaterEqual(data_dist['total'], 30)
        self.assertIn("Mandya", data_dist['districts'])
        self.assertIn("Kolar", data_dist['districts'])
        self.assertIn("Bengaluru Urban", data_dist['districts'])
        print(f"✅ Geography APIs Passed: 28 States, 8 UTs, and Karnataka's {data_dist['total']} districts verified.")

    def test_03_prevent_duplicate_registration(self):
        """Test prevention of duplicate email and duplicate username."""
        reg_data = {
            "name": "Duplicate Tester",
            "username": "basavaraj_g", # duplicate username
            "email": "testfarmer_vtu@example.com", # duplicate email
            "phone": "9876543210",
            "state": "Karnataka",
            "district": "Mandya",
            "password": "AnotherPassword@123",
            "confirm_password": "AnotherPassword@123"
        }
        resp = self.client.post('/register', data=reg_data, follow_redirects=True)
        self.assertEqual(resp.status_code, 409)
        print("✅ Duplicate Prevention Passed: Duplicate registration blocked with HTTP 409.")

    def test_04_login_and_session(self):
        """Test authentic login and session state."""
        login_data = {
            "username": "testfarmer_vtu@example.com",
            "password": "FarmerPassword@123"
        }
        resp = self.client.post('/login', data=login_data, follow_redirects=True)
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"Basavaraj Gowda", resp.data)

        # Test invalid login credentials
        bad_login = {
            "username": "testfarmer_vtu@example.com",
            "password": "WrongPassword999"
        }
        bad_resp = self.client.post('/login', data=bad_login, follow_redirects=True)
        self.assertEqual(bad_resp.status_code, 401)
        print("✅ Login & Session Passed: Valid login succeeded, invalid login rejected with 401.")

    def test_05_crop_recommendation_ml_model(self):
        """Test ML crop recommendation endpoint with soil parameters."""
        with self.client.session_transaction() as sess:
            sess['user_id'] = 1
            sess['user_name'] = 'Basavaraj Gowda'

        payload = {
            "N": 90,
            "P": 42,
            "K": 43,
            "ph": 6.5,
            "temperature": 21.0,
            "humidity": 82.0,
            "rainfall": 210.0
        }
        resp = self.client.post('/get_crop_recommendation', json=payload)
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertTrue(data['success'])
        self.assertEqual(data['crop'].lower(), 'rice')
        self.assertGreater(data['confidence'], 80.0)
        self.assertIn('agronomic_guide', data)
        print(f"✅ ML Crop Recommendation Passed: Predicted '{data['crop']}' with {data['confidence']}% confidence.")

    def test_06_market_prices_search_and_comparison(self):
        """Test market price service for search, filtering, and best market calculation."""
        res = market_service.search_market_prices(commodity="Tomato")
        self.assertGreater(res['total_count'], 0)
        self.assertIsNotNone(res['stats'])
        self.assertIn("Kolar APMC", res['stats']['best_market'])
        self.assertGreater(res['stats']['highest_modal'], res['stats']['lowest_modal'])

        # District-wise filtering
        kolar_res = market_service.search_market_prices(commodity="Tomato", district="Kolar")
        self.assertGreater(kolar_res['total_count'], 0)
        self.assertEqual(kolar_res['records'][0]['district'], "Kolar")

        # Search for Onion
        onion_res = market_service.search_market_prices(commodity="Onion")
        self.assertGreater(onion_res['total_count'], 0)
        print(f"✅ Market Prices Service Passed: Tomato mandis={res['total_count']}, Best={res['stats']['best_market']} (₹{res['stats']['highest_modal']}/qtl).")

    def test_07_multilingual_voice_assistant_across_modules(self):
        """Test multilingual voice assistant across 5 Indian languages and all 6 modules."""
        # 1. Market Price in Kannada
        r_kn = voice_service.process_voice_query("ಟೊಮೆಟೊ ಬೆಲೆ ಎಷ್ಟು?", "kn-IN")
        self.assertEqual(r_kn['intent'], "market_price")
        self.assertEqual(r_kn['crop'], "Tomato")
        self.assertIn("ಮಾರುಕಟ್ಟೆ", r_kn['answer'])

        # 2. Market Price in Hindi
        r_hi = voice_service.process_voice_query("टमाटर का मंडी भाव क्या है?", "hi-IN")
        self.assertEqual(r_hi['intent'], "market_price")
        self.assertEqual(r_hi['crop'], "Tomato")
        self.assertIn("टमाटर", r_hi['answer'])

        # 3. Market Price in Telugu
        r_te = voice_service.process_voice_query("టమోటా మార్కెట్ ధర ఎంత?", "te-IN")
        self.assertEqual(r_te['intent'], "market_price")
        self.assertEqual(r_te['crop'], "Tomato")
        self.assertIn("ధర", r_te['answer'])

        # 4. Market Price in Tamil
        r_ta = voice_service.process_voice_query("தக்காளி விலை என்ன?", "ta-IN")
        self.assertEqual(r_ta['intent'], "market_price")
        self.assertEqual(r_ta['crop'], "Tomato")
        self.assertIn("விலை", r_ta['answer'])

        # 5. Crop Recommendation Voice with soil parameters (N-P-K)
        r_crop = voice_service.process_voice_query("Nitrogen 90 Phosphorus 42 Potassium 43 recommend crop", "en-IN", current_module="crop_recommendation")
        self.assertEqual(r_crop['intent'], "crop_recommendation")
        self.assertIsNotNone(r_crop.get('predicted_crop'))
        self.assertGreater(r_crop.get('confidence'), 50.0)

        # 6. Weather Voice Query
        r_weather = voice_service.process_voice_query("Will it rain today weather forecast?", "en-IN", current_module="weather")
        self.assertEqual(r_weather['intent'], "weather_forecast")
        self.assertIn("temperature", r_weather['answer'].lower())

        # 7. Disease Detection Voice Query
        r_disease = voice_service.process_voice_query("ಟೊಮೆಟೊ ರೋಗಕ್ಕೆ ಯಾವ ಔಷಧಿ ಸಿಂಪಡಿಸಬೇಕು?", "kn-IN", current_module="disease_detection")
        self.assertEqual(r_disease['intent'], "disease_detection")
        self.assertIn("ಮ್ಯಾಂಕೋಜೆಬ್", r_disease['answer'])

        # 8. Profile Voice Query
        r_prof = voice_service.process_voice_query("ನನ್ನ ಪ್ರೊಫೈಲ್ ಮಾಹಿತಿ ತಿಳಿಸಿ", "kn-IN", current_module="profile")
        self.assertEqual(r_prof['intent'], "farmer_profile")

        # 9. Voice Endpoint POST /api/voice_assistant with context
        with self.client.session_transaction() as sess:
            sess['user_id'] = 1
            sess['user_name'] = 'Basavaraj Gowda'

        api_resp = self.client.post('/api/voice_assistant', json={
            "question": "ಈರುಳ್ಳಿ ದರ ತಿಳಿಸಿ",
            "language": "kn-IN",
            "module": "market_prices",
            "context": {"last_crop": "Tomato"}
        })
        self.assertEqual(api_resp.status_code, 200)
        api_data = api_resp.get_json()
        self.assertEqual(api_data['crop'], "Onion")
        self.assertIn("ಈರುಳ್ಳಿ", api_data['answer'])

        print("✅ Multilingual Voice Assistant Passed: Tested kn-IN, hi-IN, te-IN, ta-IN, en-IN across all 6 modules.")

    def test_08_disease_detection_ml_inference(self):
        """Test leaf disease diagnosis ML model inference."""
        sample_path = os.path.join("static", "uploads", "1_1793722755_tomato_late_blight.jpg")
        diag = predict_crop_disease(sample_path)
        self.assertIsNotNone(diag['disease_name'])
        self.assertGreater(diag['confidence'], 60.0)
        self.assertTrue(len(diag['chemical_control']) > 10)
        self.assertTrue(len(diag['symptoms']) > 10)
        self.assertTrue(len(diag['organic_control']) > 10)
        print(f"✅ Disease Detection ML Passed: Predicted '{diag['disease_name']}' with {diag['confidence']}% confidence.")

    def test_09_navigation_and_routes(self):
        """Test accessibility of all core module routes."""
        with self.client.session_transaction() as sess:
            sess['user_id'] = 1
            sess['user_name'] = 'Basavaraj Gowda'

        routes = [
            '/dashboard',
            '/crop_recommendation',
            '/disease_detection',
            '/market_prices',
            '/voice_assistant',
            '/weather',
            '/profile'
        ]
        for r in routes:
            resp = self.client.get(r)
            self.assertEqual(resp.status_code, 200, f"Route {r} returned status {resp.status_code}")
        print("✅ Route Navigation Passed: All 7 core agricultural modules returned HTTP 200 OK.")

if __name__ == '__main__':
    unittest.main()
