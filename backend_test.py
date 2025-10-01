#!/usr/bin/env python3
"""
Comprehensive Backend Testing for Savvy AI
Tests all backend endpoints and functionality
"""

import requests
import json
import time
import uuid
from typing import Dict, Any

# Backend URL from frontend/.env
BACKEND_URL = "https://honest-ai-1.preview.emergentagent.com/api"

class SavvyAITester:
    def __init__(self):
        self.session = requests.Session()
        self.test_results = []
        
    def log_test(self, test_name: str, success: bool, details: str = ""):
        """Log test results"""
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} {test_name}")
        if details:
            print(f"   Details: {details}")
        self.test_results.append({
            "test": test_name,
            "success": success,
            "details": details
        })
        
    def test_health_endpoint(self):
        """Test GET /api/health endpoint"""
        try:
            response = self.session.get(f"{BACKEND_URL}/health", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if "status" in data and "message" in data:
                    if data["status"] == "healthy" and "Savvy AI" in data["message"]:
                        self.log_test("Health Endpoint", True, f"Status: {data['status']}, Message: {data['message']}")
                        return True
                    else:
                        self.log_test("Health Endpoint", False, f"Unexpected response format: {data}")
                        return False
                else:
                    self.log_test("Health Endpoint", False, f"Missing required fields in response: {data}")
                    return False
            else:
                self.log_test("Health Endpoint", False, f"HTTP {response.status_code}: {response.text}")
                return False
                
        except Exception as e:
            self.log_test("Health Endpoint", False, f"Request failed: {str(e)}")
            return False
            
    def test_status_endpoint(self):
        """Test GET /api/status endpoint"""
        try:
            response = self.session.get(f"{BACKEND_URL}/status", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                expected_fields = ["backend", "llm_configured", "model"]
                
                if all(field in data for field in expected_fields):
                    if (data["backend"] == "running" and 
                        data["llm_configured"] == True and 
                        data["model"] == "gpt-4o"):
                        self.log_test("Status Endpoint", True, f"Backend: {data['backend']}, LLM: {data['llm_configured']}, Model: {data['model']}")
                        return True
                    else:
                        self.log_test("Status Endpoint", False, f"Unexpected values: {data}")
                        return False
                else:
                    self.log_test("Status Endpoint", False, f"Missing fields in response: {data}")
                    return False
            else:
                self.log_test("Status Endpoint", False, f"HTTP {response.status_code}: {response.text}")
                return False
                
        except Exception as e:
            self.log_test("Status Endpoint", False, f"Request failed: {str(e)}")
            return False
            
    def test_feedback_mode(self, mode: str, test_text: str, include_suggestions: bool = False):
        """Test feedback generation for a specific mode"""
        try:
            payload = {
                "text": test_text,
                "mode": mode,
                "include_suggestions": include_suggestions
            }
            
            response = self.session.post(
                f"{BACKEND_URL}/feedback", 
                json=payload,
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                required_fields = ["critique", "counterpoints", "session_id"]
                
                if all(field in data for field in required_fields):
                    # Check if session_id is valid UUID
                    try:
                        uuid.UUID(data["session_id"])
                        session_id_valid = True
                    except ValueError:
                        session_id_valid = False
                    
                    # Check suggestions field based on include_suggestions
                    suggestions_correct = True
                    if include_suggestions:
                        if "suggestions" not in data or data["suggestions"] is None:
                            suggestions_correct = False
                    else:
                        if data.get("suggestions") is not None:
                            suggestions_correct = False
                    
                    # Check content quality
                    critique_length = len(data["critique"]) if data["critique"] else 0
                    counterpoints_length = len(data["counterpoints"]) if data["counterpoints"] else 0
                    
                    if (session_id_valid and suggestions_correct and 
                        critique_length > 10 and counterpoints_length > 10):
                        
                        details = f"Mode: {mode}, Critique: {critique_length} chars, Counterpoints: {counterpoints_length} chars"
                        if include_suggestions and data.get("suggestions"):
                            details += f", Suggestions: {len(data['suggestions'])} chars"
                        
                        self.log_test(f"Feedback Generation - {mode.title()} Mode", True, details)
                        return True, data
                    else:
                        issues = []
                        if not session_id_valid:
                            issues.append("Invalid session_id")
                        if not suggestions_correct:
                            issues.append("Incorrect suggestions handling")
                        if critique_length <= 10:
                            issues.append("Critique too short")
                        if counterpoints_length <= 10:
                            issues.append("Counterpoints too short")
                        
                        self.log_test(f"Feedback Generation - {mode.title()} Mode", False, f"Issues: {', '.join(issues)}")
                        return False, data
                else:
                    self.log_test(f"Feedback Generation - {mode.title()} Mode", False, f"Missing required fields: {data}")
                    return False, data
            else:
                self.log_test(f"Feedback Generation - {mode.title()} Mode", False, f"HTTP {response.status_code}: {response.text}")
                return False, None
                
        except Exception as e:
            self.log_test(f"Feedback Generation - {mode.title()} Mode", False, f"Request failed: {str(e)}")
            return False, None
            
    def test_easter_egg(self):
        """Test Easter egg functionality"""
        try:
            payload = {
                "text": "Please be nice to me when giving feedback",
                "mode": "honest",
                "include_suggestions": False
            }
            
            response = self.session.post(
                f"{BACKEND_URL}/feedback", 
                json=payload,
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                
                # Check if it's the Easter egg response
                if ("No. That's not what I do" in data.get("critique", "") and
                    "contradictory" in data.get("counterpoints", "").lower()):
                    self.log_test("Easter Egg Functionality", True, "Detected 'be nice' and returned snarky response")
                    return True
                else:
                    self.log_test("Easter Egg Functionality", False, f"Did not trigger Easter egg: {data}")
                    return False
            else:
                self.log_test("Easter Egg Functionality", False, f"HTTP {response.status_code}: {response.text}")
                return False
                
        except Exception as e:
            self.log_test("Easter Egg Functionality", False, f"Request failed: {str(e)}")
            return False
            
    def test_error_handling(self):
        """Test various error conditions"""
        error_tests = [
            {
                "name": "Empty Text",
                "payload": {"text": "", "mode": "honest", "include_suggestions": False},
                "expected_status": 400
            },
            {
                "name": "Short Text",
                "payload": {"text": "Hi", "mode": "honest", "include_suggestions": False},
                "expected_status": 400
            },
            {
                "name": "Long Text",
                "payload": {"text": "x" * 5001, "mode": "honest", "include_suggestions": False},
                "expected_status": 422  # Pydantic validation error
            },
            {
                "name": "Invalid Mode",
                "payload": {"text": "This is a test text for validation", "mode": "invalid", "include_suggestions": False},
                "expected_status": 422
            }
        ]
        
        all_passed = True
        
        for test in error_tests:
            try:
                response = self.session.post(
                    f"{BACKEND_URL}/feedback", 
                    json=test["payload"],
                    timeout=10
                )
                
                if response.status_code == test["expected_status"]:
                    self.log_test(f"Error Handling - {test['name']}", True, f"Correctly returned HTTP {response.status_code}")
                else:
                    self.log_test(f"Error Handling - {test['name']}", False, f"Expected {test['expected_status']}, got {response.status_code}")
                    all_passed = False
                    
            except Exception as e:
                self.log_test(f"Error Handling - {test['name']}", False, f"Request failed: {str(e)}")
                all_passed = False
                
        return all_passed
        
    def test_suggestions_toggle(self):
        """Test suggestions toggle functionality"""
        test_text = "I want to start a business selling ice to eskimos"
        
        # Test with suggestions enabled
        success_with, data_with = self.test_feedback_mode("honest", test_text, include_suggestions=True)
        
        # Test with suggestions disabled  
        success_without, data_without = self.test_feedback_mode("honest", test_text, include_suggestions=False)
        
        if success_with and success_without:
            # Verify suggestions behavior
            has_suggestions_when_enabled = data_with.get("suggestions") is not None
            no_suggestions_when_disabled = data_without.get("suggestions") is None
            
            if has_suggestions_when_enabled and no_suggestions_when_disabled:
                self.log_test("Suggestions Toggle", True, "Correctly handles suggestions toggle")
                return True
            else:
                issues = []
                if not has_suggestions_when_enabled:
                    issues.append("No suggestions when enabled")
                if not no_suggestions_when_disabled:
                    issues.append("Has suggestions when disabled")
                self.log_test("Suggestions Toggle", False, f"Issues: {', '.join(issues)}")
                return False
        else:
            self.log_test("Suggestions Toggle", False, "Failed to test both modes")
            return False
            
    def run_comprehensive_tests(self):
        """Run all backend tests"""
        print("🚀 Starting Savvy AI Backend Comprehensive Testing")
        print("=" * 60)
        
        # Test basic endpoints
        print("\n📡 Testing Basic Endpoints...")
        health_ok = self.test_health_endpoint()
        status_ok = self.test_status_endpoint()
        
        # Test feedback generation for all modes
        print("\n🤖 Testing Feedback Generation...")
        
        test_cases = [
            ("mild", "I think my startup idea is pretty good. It's an app for ordering food online."),
            ("honest", "My revolutionary idea: a social network for pets. I think it will change the world."),
            ("brutal", "I want to build another To-Do list app because there aren't enough already.")
        ]
        
        feedback_results = []
        for mode, text in test_cases:
            success, data = self.test_feedback_mode(mode, text)
            feedback_results.append(success)
            
        # Test suggestions toggle
        print("\n🔄 Testing Suggestions Toggle...")
        suggestions_ok = self.test_suggestions_toggle()
        
        # Test Easter egg
        print("\n🥚 Testing Easter Egg...")
        easter_egg_ok = self.test_easter_egg()
        
        # Test error handling
        print("\n⚠️  Testing Error Handling...")
        error_handling_ok = self.test_error_handling()
        
        # Summary
        print("\n" + "=" * 60)
        print("📊 TEST SUMMARY")
        print("=" * 60)
        
        total_tests = len(self.test_results)
        passed_tests = sum(1 for result in self.test_results if result["success"])
        
        print(f"Total Tests: {total_tests}")
        print(f"Passed: {passed_tests}")
        print(f"Failed: {total_tests - passed_tests}")
        print(f"Success Rate: {(passed_tests/total_tests)*100:.1f}%")
        
        # Critical issues
        critical_failures = []
        if not health_ok:
            critical_failures.append("Health endpoint not working")
        if not status_ok:
            critical_failures.append("Status endpoint not working")
        if not all(feedback_results):
            critical_failures.append("Feedback generation failing")
        if not suggestions_ok:
            critical_failures.append("Suggestions toggle not working")
        if not easter_egg_ok:
            critical_failures.append("Easter egg not working")
            
        if critical_failures:
            print(f"\n🚨 CRITICAL ISSUES:")
            for issue in critical_failures:
                print(f"   - {issue}")
        else:
            print(f"\n✅ All critical functionality working!")
            
        return passed_tests == total_tests

if __name__ == "__main__":
    tester = SavvyAITester()
    success = tester.run_comprehensive_tests()
    
    if success:
        print("\n🎉 All tests passed! Backend is fully functional.")
        exit(0)
    else:
        print("\n💥 Some tests failed. Check the details above.")
        exit(1)