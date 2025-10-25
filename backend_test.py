#!/usr/bin/env python3
"""
Comprehensive Backend API Testing for Pill Reminder App
Tests all authentication, medication CRUD, intake tracking, and statistics endpoints
"""

import requests
import json
from datetime import datetime, timedelta
import base64
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv('/app/frontend/.env')

# Get backend URL from environment
BACKEND_URL = os.getenv('EXPO_PUBLIC_BACKEND_URL', 'https://meditrack-11.preview.emergentagent.com')
API_BASE = f"{BACKEND_URL}/api"

print(f"Testing backend at: {API_BASE}")

class APITester:
    def __init__(self):
        self.session = requests.Session()
        self.user1_token = None
        self.user2_token = None
        self.user1_id = None
        self.user2_id = None
        self.medication1_id = None
        self.medication2_id = None
        self.intake1_id = None
        self.test_results = []
        
    def log_result(self, test_name, success, message="", response_data=None):
        """Log test results"""
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status}: {test_name}")
        if message:
            print(f"   {message}")
        if response_data and not success:
            print(f"   Response: {response_data}")
        print()
        
        self.test_results.append({
            'test': test_name,
            'success': success,
            'message': message,
            'response': response_data
        })
    
    def test_user_registration(self):
        """Test user registration with valid data"""
        print("=== Testing User Registration ===")
        
        # Test User 1 Registration
        import time
        timestamp = str(int(time.time()))
        self.timestamp = timestamp  # Store for use in other methods
        user1_data = {
            "email": f"alice.johnson.{timestamp}@example.com",
            "password": "SecurePass123!",
            "name": "Alice Johnson"
        }
        
        try:
            response = self.session.post(f"{API_BASE}/auth/register", json=user1_data)
            if response.status_code == 201 or response.status_code == 200:
                data = response.json()
                self.user1_token = data['access_token']
                self.user1_id = data['user']['id']
                self.log_result("User 1 Registration", True, f"User ID: {self.user1_id}")
            else:
                self.log_result("User 1 Registration", False, f"Status: {response.status_code}", response.text)
        except Exception as e:
            self.log_result("User 1 Registration", False, f"Exception: {str(e)}")
        
        # Test User 2 Registration
        user2_data = {
            "email": f"bob.smith.{self.timestamp}@example.com", 
            "password": "MyPassword456!",
            "name": "Bob Smith"
        }
        
        try:
            response = self.session.post(f"{API_BASE}/auth/register", json=user2_data)
            if response.status_code == 201 or response.status_code == 200:
                data = response.json()
                self.user2_token = data['access_token']
                self.user2_id = data['user']['id']
                self.log_result("User 2 Registration", True, f"User ID: {self.user2_id}")
            else:
                self.log_result("User 2 Registration", False, f"Status: {response.status_code}", response.text)
        except Exception as e:
            self.log_result("User 2 Registration", False, f"Exception: {str(e)}")
        
        # Test duplicate email registration (should fail)
        try:
            response = self.session.post(f"{API_BASE}/auth/register", json=user1_data)
            if response.status_code == 400:
                self.log_result("Duplicate Email Registration (should fail)", True, "Correctly rejected duplicate email")
            else:
                self.log_result("Duplicate Email Registration (should fail)", False, f"Expected 400, got {response.status_code}")
        except Exception as e:
            self.log_result("Duplicate Email Registration (should fail)", False, f"Exception: {str(e)}")
    
    def test_user_login(self):
        """Test user login functionality"""
        print("=== Testing User Login ===")
        
        # Test correct credentials
        login_data = {
            "email": f"alice.johnson.{self.timestamp}@example.com",
            "password": "SecurePass123!"
        }
        
        try:
            response = self.session.post(f"{API_BASE}/auth/login", json=login_data)
            if response.status_code == 200:
                data = response.json()
                token = data.get('access_token')
                if token:
                    self.log_result("Login with correct credentials", True, "Token received")
                else:
                    self.log_result("Login with correct credentials", False, "No token in response")
            else:
                self.log_result("Login with correct credentials", False, f"Status: {response.status_code}", response.text)
        except Exception as e:
            self.log_result("Login with correct credentials", False, f"Exception: {str(e)}")
        
        # Test incorrect credentials
        wrong_login = {
            "email": f"alice.johnson.{self.timestamp}@example.com",
            "password": "WrongPassword"
        }
        
        try:
            response = self.session.post(f"{API_BASE}/auth/login", json=wrong_login)
            if response.status_code == 401:
                self.log_result("Login with incorrect credentials (should fail)", True, "Correctly rejected wrong password")
            else:
                self.log_result("Login with incorrect credentials (should fail)", False, f"Expected 401, got {response.status_code}")
        except Exception as e:
            self.log_result("Login with incorrect credentials (should fail)", False, f"Exception: {str(e)}")
    
    def test_protected_endpoints(self):
        """Test protected endpoints with and without tokens"""
        print("=== Testing Protected Endpoints ===")
        
        # Test without token (should fail)
        try:
            response = self.session.get(f"{API_BASE}/auth/me")
            if response.status_code == 401 or response.status_code == 403:
                self.log_result("Protected endpoint without token (should fail)", True, "Correctly rejected request without token")
            else:
                self.log_result("Protected endpoint without token (should fail)", False, f"Expected 401/403, got {response.status_code}")
        except Exception as e:
            self.log_result("Protected endpoint without token (should fail)", False, f"Exception: {str(e)}")
        
        # Test with valid token
        if self.user1_token:
            headers = {"Authorization": f"Bearer {self.user1_token}"}
            try:
                response = self.session.get(f"{API_BASE}/auth/me", headers=headers)
                if response.status_code == 200:
                    data = response.json()
                    if data.get('email') == f"alice.johnson.{self.timestamp}@example.com":
                        self.log_result("Protected endpoint with valid token", True, f"User: {data.get('name')}")
                    else:
                        self.log_result("Protected endpoint with valid token", False, f"Wrong user data returned. Expected: alice.johnson.{self.timestamp}@example.com, Got: {data.get('email')}")
                else:
                    self.log_result("Protected endpoint with valid token", False, f"Status: {response.status_code}", response.text)
            except Exception as e:
                self.log_result("Protected endpoint with valid token", False, f"Exception: {str(e)}")
    
    def test_medication_crud(self):
        """Test medication CRUD operations"""
        print("=== Testing Medication CRUD ===")
        
        if not self.user1_token:
            self.log_result("Medication CRUD", False, "No user token available")
            return
        
        headers = {"Authorization": f"Bearer {self.user1_token}"}
        
        # Create medication with all fields
        medication_data = {
            "name": "Lisinopril",
            "dosage": "10mg",
            "frequency": "daily",
            "times": ["08:00"],
            "start_date": datetime.utcnow().isoformat(),
            "end_date": (datetime.utcnow() + timedelta(days=30)).isoformat(),
            "quantity": 30,
            "refill_reminder_days": 5,
            "instructions": "Take with food in the morning"
        }
        
        try:
            response = self.session.post(f"{API_BASE}/medications", json=medication_data, headers=headers)
            if response.status_code == 200 or response.status_code == 201:
                data = response.json()
                self.medication1_id = data.get('id')
                self.log_result("Create medication (full data)", True, f"Medication ID: {self.medication1_id}")
            else:
                self.log_result("Create medication (full data)", False, f"Status: {response.status_code}", response.text)
        except Exception as e:
            self.log_result("Create medication (full data)", False, f"Exception: {str(e)}")
        
        # Create medication with minimal fields
        minimal_med = {
            "name": "Vitamin D3",
            "dosage": "1000 IU",
            "frequency": "daily",
            "times": ["20:00"],
            "start_date": datetime.utcnow().isoformat()
        }
        
        try:
            response = self.session.post(f"{API_BASE}/medications", json=minimal_med, headers=headers)
            if response.status_code == 200 or response.status_code == 201:
                data = response.json()
                self.medication2_id = data.get('id')
                self.log_result("Create medication (minimal data)", True, f"Medication ID: {self.medication2_id}")
            else:
                self.log_result("Create medication (minimal data)", False, f"Status: {response.status_code}", response.text)
        except Exception as e:
            self.log_result("Create medication (minimal data)", False, f"Exception: {str(e)}")
        
        # Get all medications
        try:
            response = self.session.get(f"{API_BASE}/medications", headers=headers)
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list) and len(data) >= 2:
                    self.log_result("Get all medications", True, f"Found {len(data)} medications")
                else:
                    self.log_result("Get all medications", False, f"Expected list with 2+ items, got: {data}")
            else:
                self.log_result("Get all medications", False, f"Status: {response.status_code}", response.text)
        except Exception as e:
            self.log_result("Get all medications", False, f"Exception: {str(e)}")
        
        # Get single medication
        if self.medication1_id:
            try:
                response = self.session.get(f"{API_BASE}/medications/{self.medication1_id}", headers=headers)
                if response.status_code == 200:
                    data = response.json()
                    if data.get('name') == "Lisinopril":
                        self.log_result("Get single medication", True, f"Retrieved: {data.get('name')}")
                    else:
                        self.log_result("Get single medication", False, "Wrong medication data")
                else:
                    self.log_result("Get single medication", False, f"Status: {response.status_code}", response.text)
            except Exception as e:
                self.log_result("Get single medication", False, f"Exception: {str(e)}")
        
        # Update medication
        if self.medication1_id:
            update_data = {
                "name": "Lisinopril",
                "dosage": "20mg",  # Changed dosage
                "frequency": "daily",
                "times": ["08:00"],
                "start_date": datetime.utcnow().isoformat(),
                "instructions": "Take with food in the morning - UPDATED"
            }
            
            try:
                response = self.session.put(f"{API_BASE}/medications/{self.medication1_id}", json=update_data, headers=headers)
                if response.status_code == 200:
                    data = response.json()
                    if data.get('dosage') == "20mg":
                        self.log_result("Update medication", True, "Dosage updated successfully")
                    else:
                        self.log_result("Update medication", False, "Update not reflected")
                else:
                    self.log_result("Update medication", False, f"Status: {response.status_code}", response.text)
            except Exception as e:
                self.log_result("Update medication", False, f"Exception: {str(e)}")
        
        # Test data isolation (user2 shouldn't see user1's medications)
        if self.user2_token:
            headers2 = {"Authorization": f"Bearer {self.user2_token}"}
            try:
                response = self.session.get(f"{API_BASE}/medications", headers=headers2)
                if response.status_code == 200:
                    data = response.json()
                    if isinstance(data, list) and len(data) == 0:
                        self.log_result("Data isolation test", True, "User 2 sees no medications (correct)")
                    else:
                        self.log_result("Data isolation test", False, f"User 2 sees {len(data)} medications (should be 0)")
                else:
                    self.log_result("Data isolation test", False, f"Status: {response.status_code}", response.text)
            except Exception as e:
                self.log_result("Data isolation test", False, f"Exception: {str(e)}")
    
    def test_medication_intakes(self):
        """Test medication intake tracking"""
        print("=== Testing Medication Intakes ===")
        
        if not self.user1_token or not self.medication1_id:
            self.log_result("Medication Intakes", False, "Missing user token or medication ID")
            return
        
        headers = {"Authorization": f"Bearer {self.user1_token}"}
        
        # Create intake record
        intake_data = {
            "medication_id": self.medication1_id,
            "scheduled_time": datetime.utcnow().isoformat(),
            "status": "taken",
            "taken_time": datetime.utcnow().isoformat(),
            "notes": "Taken with breakfast"
        }
        
        try:
            response = self.session.post(f"{API_BASE}/intakes", json=intake_data, headers=headers)
            if response.status_code == 200 or response.status_code == 201:
                data = response.json()
                self.intake1_id = data.get('id')
                self.log_result("Create intake record", True, f"Intake ID: {self.intake1_id}")
            else:
                self.log_result("Create intake record", False, f"Status: {response.status_code}", response.text)
        except Exception as e:
            self.log_result("Create intake record", False, f"Exception: {str(e)}")
        
        # Create another intake for today
        intake_data2 = {
            "medication_id": self.medication1_id,
            "scheduled_time": (datetime.utcnow() + timedelta(hours=12)).isoformat(),
            "status": "pending"
        }
        
        try:
            response = self.session.post(f"{API_BASE}/intakes", json=intake_data2, headers=headers)
            if response.status_code == 200 or response.status_code == 201:
                self.log_result("Create second intake record", True, "Created pending intake")
            else:
                self.log_result("Create second intake record", False, f"Status: {response.status_code}", response.text)
        except Exception as e:
            self.log_result("Create second intake record", False, f"Exception: {str(e)}")
        
        # Get all intakes
        try:
            response = self.session.get(f"{API_BASE}/intakes", headers=headers)
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list) and len(data) >= 1:
                    self.log_result("Get all intakes", True, f"Found {len(data)} intakes")
                else:
                    self.log_result("Get all intakes", False, f"Expected list with 1+ items, got: {data}")
            else:
                self.log_result("Get all intakes", False, f"Status: {response.status_code}", response.text)
        except Exception as e:
            self.log_result("Get all intakes", False, f"Exception: {str(e)}")
        
        # Get today's intakes
        try:
            response = self.session.get(f"{API_BASE}/intakes/today", headers=headers)
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list):
                    self.log_result("Get today's intakes", True, f"Found {len(data)} today's intakes")
                else:
                    self.log_result("Get today's intakes", False, f"Expected list, got: {data}")
            else:
                self.log_result("Get today's intakes", False, f"Status: {response.status_code}", response.text)
        except Exception as e:
            self.log_result("Get today's intakes", False, f"Exception: {str(e)}")
        
        # Update intake status
        if self.intake1_id:
            update_data = {
                "medication_id": self.medication1_id,
                "scheduled_time": datetime.utcnow().isoformat(),
                "status": "skipped",
                "notes": "Forgot to take it"
            }
            
            try:
                response = self.session.put(f"{API_BASE}/intakes/{self.intake1_id}", json=update_data, headers=headers)
                if response.status_code == 200:
                    data = response.json()
                    if data.get('status') == "skipped":
                        self.log_result("Update intake status", True, "Status updated to skipped")
                    else:
                        self.log_result("Update intake status", False, "Status not updated correctly")
                else:
                    self.log_result("Update intake status", False, f"Status: {response.status_code}", response.text)
            except Exception as e:
                self.log_result("Update intake status", False, f"Exception: {str(e)}")
        
        # Test filtering by medication_id
        try:
            response = self.session.get(f"{API_BASE}/intakes?medication_id={self.medication1_id}", headers=headers)
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list):
                    self.log_result("Filter intakes by medication_id", True, f"Found {len(data)} intakes for medication")
                else:
                    self.log_result("Filter intakes by medication_id", False, f"Expected list, got: {data}")
            else:
                self.log_result("Filter intakes by medication_id", False, f"Status: {response.status_code}", response.text)
        except Exception as e:
            self.log_result("Filter intakes by medication_id", False, f"Exception: {str(e)}")
    
    def test_statistics_api(self):
        """Test adherence statistics"""
        print("=== Testing Statistics API ===")
        
        if not self.user1_token:
            self.log_result("Statistics API", False, "No user token available")
            return
        
        headers = {"Authorization": f"Bearer {self.user1_token}"}
        
        # Get adherence stats
        try:
            response = self.session.get(f"{API_BASE}/stats/adherence", headers=headers)
            if response.status_code == 200:
                data = response.json()
                required_fields = ['total', 'taken', 'skipped', 'pending', 'adherence_rate']
                if all(field in data for field in required_fields):
                    self.log_result("Get adherence stats", True, f"Adherence rate: {data.get('adherence_rate')}%")
                else:
                    self.log_result("Get adherence stats", False, f"Missing required fields. Got: {list(data.keys())}")
            else:
                self.log_result("Get adherence stats", False, f"Status: {response.status_code}", response.text)
        except Exception as e:
            self.log_result("Get adherence stats", False, f"Exception: {str(e)}")
        
        # Test stats with date range
        start_date = (datetime.utcnow() - timedelta(days=7)).isoformat()
        end_date = datetime.utcnow().isoformat()
        
        try:
            response = self.session.get(f"{API_BASE}/stats/adherence?start_date={start_date}&end_date={end_date}", headers=headers)
            if response.status_code == 200:
                data = response.json()
                if 'adherence_rate' in data:
                    self.log_result("Get stats with date range", True, f"7-day adherence: {data.get('adherence_rate')}%")
                else:
                    self.log_result("Get stats with date range", False, "Missing adherence_rate field")
            else:
                self.log_result("Get stats with date range", False, f"Status: {response.status_code}", response.text)
        except Exception as e:
            self.log_result("Get stats with date range", False, f"Exception: {str(e)}")
    
    def test_ocr_endpoint(self):
        """Test OCR processing endpoint"""
        print("=== Testing OCR Endpoint ===")
        
        if not self.user1_token:
            self.log_result("OCR Endpoint", False, "No user token available")
            return
        
        headers = {"Authorization": f"Bearer {self.user1_token}"}
        
        # Create a simple base64 encoded image (placeholder)
        sample_image = base64.b64encode(b"fake_image_data").decode('utf-8')
        
        ocr_data = {
            "image": sample_image
        }
        
        try:
            response = self.session.post(f"{API_BASE}/ocr/process", json=ocr_data, headers=headers)
            if response.status_code == 200:
                data = response.json()
                if 'text' in data and 'parsed_data' in data:
                    self.log_result("OCR processing", True, f"Extracted text: {data.get('text')[:50]}...")
                else:
                    self.log_result("OCR processing", False, "Missing required fields in response")
            else:
                self.log_result("OCR processing", False, f"Status: {response.status_code}", response.text)
        except Exception as e:
            self.log_result("OCR processing", False, f"Exception: {str(e)}")
    
    def test_edge_cases(self):
        """Test edge cases and error handling"""
        print("=== Testing Edge Cases ===")
        
        if not self.user1_token:
            self.log_result("Edge Cases", False, "No user token available")
            return
        
        headers = {"Authorization": f"Bearer {self.user1_token}"}
        
        # Test invalid medication ID
        try:
            response = self.session.get(f"{API_BASE}/medications/invalid_id", headers=headers)
            if response.status_code == 400 or response.status_code == 404:
                self.log_result("Invalid medication ID", True, "Correctly handled invalid ID")
            else:
                self.log_result("Invalid medication ID", False, f"Expected 400/404, got {response.status_code}")
        except Exception as e:
            self.log_result("Invalid medication ID", False, f"Exception: {str(e)}")
        
        # Test invalid token
        invalid_headers = {"Authorization": "Bearer invalid_token_here"}
        try:
            response = self.session.get(f"{API_BASE}/medications", headers=invalid_headers)
            if response.status_code == 401:
                self.log_result("Invalid token", True, "Correctly rejected invalid token")
            else:
                self.log_result("Invalid token", False, f"Expected 401, got {response.status_code}")
        except Exception as e:
            self.log_result("Invalid token", False, f"Exception: {str(e)}")
        
        # Test missing required fields in medication creation
        incomplete_med = {
            "name": "Test Med"
            # Missing required fields
        }
        
        try:
            response = self.session.post(f"{API_BASE}/medications", json=incomplete_med, headers=headers)
            if response.status_code == 422 or response.status_code == 400:
                self.log_result("Missing required fields", True, "Correctly rejected incomplete data")
            else:
                self.log_result("Missing required fields", False, f"Expected 422/400, got {response.status_code}")
        except Exception as e:
            self.log_result("Missing required fields", False, f"Exception: {str(e)}")
    
    def cleanup_test_data(self):
        """Clean up test data"""
        print("=== Cleaning Up Test Data ===")
        
        if not self.user1_token:
            return
        
        headers = {"Authorization": f"Bearer {self.user1_token}"}
        
        # Delete medications (this will also delete related intakes)
        if self.medication1_id:
            try:
                response = self.session.delete(f"{API_BASE}/medications/{self.medication1_id}", headers=headers)
                if response.status_code == 200:
                    self.log_result("Delete medication 1", True, "Medication deleted successfully")
                else:
                    self.log_result("Delete medication 1", False, f"Status: {response.status_code}")
            except Exception as e:
                self.log_result("Delete medication 1", False, f"Exception: {str(e)}")
        
        if self.medication2_id:
            try:
                response = self.session.delete(f"{API_BASE}/medications/{self.medication2_id}", headers=headers)
                if response.status_code == 200:
                    self.log_result("Delete medication 2", True, "Medication deleted successfully")
                else:
                    self.log_result("Delete medication 2", False, f"Status: {response.status_code}")
            except Exception as e:
                self.log_result("Delete medication 2", False, f"Exception: {str(e)}")
    
    def run_all_tests(self):
        """Run all tests in sequence"""
        print("🧪 Starting Comprehensive Backend API Testing")
        print("=" * 60)
        
        self.test_user_registration()
        self.test_user_login()
        self.test_protected_endpoints()
        self.test_medication_crud()
        self.test_medication_intakes()
        self.test_statistics_api()
        self.test_ocr_endpoint()
        self.test_edge_cases()
        self.cleanup_test_data()
        
        # Summary
        print("=" * 60)
        print("📊 TEST SUMMARY")
        print("=" * 60)
        
        total_tests = len(self.test_results)
        passed_tests = len([r for r in self.test_results if r['success']])
        failed_tests = total_tests - passed_tests
        
        print(f"Total Tests: {total_tests}")
        print(f"Passed: {passed_tests}")
        print(f"Failed: {failed_tests}")
        print(f"Success Rate: {(passed_tests/total_tests*100):.1f}%")
        
        if failed_tests > 0:
            print("\n❌ FAILED TESTS:")
            for result in self.test_results:
                if not result['success']:
                    print(f"  - {result['test']}: {result['message']}")
        
        print("\n" + "=" * 60)
        return passed_tests, failed_tests

if __name__ == "__main__":
    tester = APITester()
    passed, failed = tester.run_all_tests()
    
    if failed == 0:
        print("🎉 All tests passed! Backend APIs are working correctly.")
    else:
        print(f"⚠️  {failed} test(s) failed. Please check the issues above.")