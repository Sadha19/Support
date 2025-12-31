import requests
import sys
import json
from datetime import datetime
import os

class SupportTicketAPITester:
    def __init__(self, base_url="https://issue-manager-32.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.token = None
        self.headers = {'Content-Type': 'application/json'}
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []

    def log_test(self, name, success, details=""):
        """Log test result"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
            print(f"✅ {name} - PASSED")
        else:
            print(f"❌ {name} - FAILED: {details}")
        
        self.test_results.append({
            "test": name,
            "status": "PASSED" if success else "FAILED",
            "details": details
        })

    def run_test(self, name, method, endpoint, expected_status, data=None, files=None, use_form_data=False):
        """Run a single API test"""
        url = f"{self.api_url}/{endpoint}"
        headers = self.headers.copy()
        
        if self.token:
            headers['Authorization'] = f'Bearer {self.token}'

        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, timeout=30)
            elif method == 'POST':
                if files or use_form_data:
                    # Remove Content-Type for multipart/form-data
                    headers.pop('Content-Type', None)
                    response = requests.post(url, data=data, files=files, headers=headers, timeout=30)
                else:
                    response = requests.post(url, json=data, headers=headers, timeout=30)
            elif method == 'PUT':
                if files or use_form_data:
                    headers.pop('Content-Type', None)
                    response = requests.put(url, data=data, files=files, headers=headers, timeout=30)
                else:
                    response = requests.put(url, json=data, headers=headers, timeout=30)
            elif method == 'DELETE':
                response = requests.delete(url, headers=headers, timeout=30)

            success = response.status_code == expected_status
            
            if success:
                self.log_test(name, True)
                try:
                    return True, response.json() if response.content else {}
                except:
                    return True, {}
            else:
                error_msg = f"Expected {expected_status}, got {response.status_code}"
                try:
                    error_detail = response.json()
                    error_msg += f" - {error_detail}"
                except:
                    error_msg += f" - {response.text[:200]}"
                self.log_test(name, False, error_msg)
                return False, {}

        except Exception as e:
            self.log_test(name, False, f"Exception: {str(e)}")
            return False, {}

    def test_login(self):
        """Test login with admin credentials"""
        print("\n" + "="*50)
        print("TESTING AUTHENTICATION")
        print("="*50)
        
        success, response = self.run_test(
            "Admin Login",
            "POST",
            "auth/login",
            200,
            data={"username": "admin", "password": "support@9078"}
        )
        
        if success and 'access_token' in response:
            self.token = response['access_token']
            print(f"   Token received: {self.token[:20]}...")
            
            # Test get current user
            success2, user_response = self.run_test(
                "Get Current User",
                "GET", 
                "auth/me",
                200
            )
            
            if success2:
                print(f"   User: {user_response.get('username')} ({user_response.get('role')})")
            
            return True
        return False

    def test_dashboard_stats(self):
        """Test dashboard statistics API"""
        print("\n" + "="*50)
        print("TESTING DASHBOARD ANALYTICS")
        print("="*50)
        
        success, response = self.run_test(
            "Dashboard Stats",
            "GET",
            "analytics/dashboard",
            200
        )
        
        if success:
            print(f"   Total Tickets: {response.get('total_tickets', 0)}")
            print(f"   Open Issues: {response.get('open_issues', 0)}")
            print(f"   In Progress: {response.get('in_progress', 0)}")
            print(f"   Resolved: {response.get('resolved', 0)}")
            print(f"   Closed: {response.get('closed', 0)}")
        
        return success

    def test_charts_data(self):
        """Test charts data API"""
        success, response = self.run_test(
            "Charts Data",
            "GET",
            "analytics/charts",
            200
        )
        
        if success:
            charts = ['issues_by_category', 'status_distribution', 'root_cause_analysis', 'contact_mode', 'tickets_by_partner']
            for chart in charts:
                if chart in response:
                    print(f"   {chart}: {len(response[chart])} items")
                else:
                    print(f"   ⚠️  Missing chart: {chart}")
        
        return success

    def test_ticket_crud(self):
        """Test ticket CRUD operations"""
        print("\n" + "="*50)
        print("TESTING TICKET CRUD OPERATIONS")
        print("="*50)
        
        # Create ticket
        ticket_data = {
            "date": "01/15/2025",
            "contact_mode": "WhatsApp",
            "status": "Open",
            "problem_reported_time": "6:10 PM",
            "responded_time": "6:25 PM",
            "time_spent_to_resolve": "45 mins",
            "partner_name": "Test Partner",
            "issue_reported_by": "Test User",
            "project": "Test Project",
            "issue_category": "AC",
            "root_cause": "Third Party Device",
            "problem_statement": "Test problem statement for API testing",
            "remarks": "Test remarks"
        }
        
        # Create ticket using form data (not JSON)
        success, create_response = self.run_test(
            "Create Ticket",
            "POST",
            "tickets",
            200,
            data=ticket_data,
            files={}  # Empty files dict to trigger form data mode
        )
        
        if not success:
            return False
        
        ticket_id = create_response.get('id')
        ticket_number = create_response.get('ticket_number')
        print(f"   Created ticket: {ticket_number} (ID: {ticket_id})")
        
        # Get all tickets
        success, tickets_response = self.run_test(
            "Get All Tickets",
            "GET",
            "tickets",
            200
        )
        
        if success:
            print(f"   Total tickets found: {len(tickets_response)}")
        
        # Get specific ticket
        success, ticket_response = self.run_test(
            "Get Specific Ticket",
            "GET",
            f"tickets/{ticket_id}",
            200
        )
        
        if success:
            print(f"   Retrieved ticket: {ticket_response.get('ticket_number')}")
        
        # Update ticket
        update_data = {
            "status": "In Progress",
            "remarks": "Updated remarks for testing"
        }
        
        # Update ticket using form data
        success, update_response = self.run_test(
            "Update Ticket",
            "PUT",
            f"tickets/{ticket_id}",
            200,
            data=update_data,
            files={}  # Empty files dict to trigger form data mode
        )
        
        if success:
            print(f"   Updated ticket status: {update_response.get('status')}")
        
        # Test filtering
        success, filtered_response = self.run_test(
            "Filter Tickets by Status",
            "GET",
            "tickets?status_filter=In Progress",
            200
        )
        
        if success:
            print(f"   Filtered tickets (In Progress): {len(filtered_response)}")
        
        # Delete ticket
        success, delete_response = self.run_test(
            "Delete Ticket",
            "DELETE",
            f"tickets/{ticket_id}",
            200
        )
        
        if success:
            print(f"   Deleted ticket: {ticket_number}")
        
        return True

    def test_export_functionality(self):
        """Test export functionality"""
        print("\n" + "="*50)
        print("TESTING EXPORT FUNCTIONALITY")
        print("="*50)
        
        # Test export without filters
        try:
            url = f"{self.api_url}/export/tickets"
            headers = {'Authorization': f'Bearer {self.token}'}
            
            response = requests.get(url, headers=headers, timeout=30)
            
            if response.status_code == 200:
                content_type = response.headers.get('content-type', '')
                if 'spreadsheet' in content_type or 'excel' in content_type:
                    self.log_test("Export All Tickets", True)
                    print(f"   Export successful, file size: {len(response.content)} bytes")
                else:
                    self.log_test("Export All Tickets", False, f"Wrong content type: {content_type}")
            else:
                self.log_test("Export All Tickets", False, f"Status: {response.status_code}")
                
        except Exception as e:
            self.log_test("Export All Tickets", False, f"Exception: {str(e)}")
        
        # Test export with filters
        try:
            url = f"{self.api_url}/export/tickets?year=2025"
            response = requests.get(url, headers=headers, timeout=30)
            
            if response.status_code == 200:
                self.log_test("Export Filtered Tickets", True)
                print(f"   Filtered export successful, file size: {len(response.content)} bytes")
            else:
                self.log_test("Export Filtered Tickets", False, f"Status: {response.status_code}")
                
        except Exception as e:
            self.log_test("Export Filtered Tickets", False, f"Exception: {str(e)}")

    def test_file_upload(self):
        """Test file upload functionality"""
        print("\n" + "="*50)
        print("TESTING FILE UPLOAD")
        print("="*50)
        
        # Create a test file
        test_file_content = "This is a test file for ticket attachment"
        
        ticket_data = {
            "date": "01/15/2025",
            "contact_mode": "Email",
            "status": "Open",
            "problem_reported_time": "9:00 AM",
            "responded_time": "9:15 AM",
            "time_spent_to_resolve": "30 mins",
            "partner_name": "File Test Partner",
            "issue_reported_by": "File Test User",
            "project": "File Test Project",
            "issue_category": "Application",
            "root_cause": "Configuration",
            "problem_statement": "Testing file upload functionality",
            "remarks": "File upload test"
        }
        
        files = {'files': ('test_file.txt', test_file_content, 'text/plain')}
        
        success, response = self.run_test(
            "Create Ticket with File",
            "POST",
            "tickets",
            200,
            data=ticket_data,
            files=files
        )
        
        if success:
            attachments = response.get('attachments', [])
            print(f"   Attachments: {len(attachments)} files")
            if attachments:
                print(f"   File names: {attachments}")
            
            # Clean up - delete the ticket
            ticket_id = response.get('id')
            if ticket_id:
                self.run_test(
                    "Cleanup File Test Ticket",
                    "DELETE",
                    f"tickets/{ticket_id}",
                    200
                )

    def run_all_tests(self):
        """Run all tests"""
        print("🚀 Starting Support Ticket API Tests")
        print(f"🌐 Base URL: {self.base_url}")
        print(f"🔗 API URL: {self.api_url}")
        
        # Test authentication first
        if not self.test_login():
            print("\n❌ Authentication failed. Cannot proceed with other tests.")
            return False
        
        # Run all other tests
        self.test_dashboard_stats()
        self.test_charts_data()
        self.test_ticket_crud()
        self.test_export_functionality()
        self.test_file_upload()
        
        # Print summary
        print("\n" + "="*50)
        print("TEST SUMMARY")
        print("="*50)
        print(f"📊 Tests Run: {self.tests_run}")
        print(f"✅ Tests Passed: {self.tests_passed}")
        print(f"❌ Tests Failed: {self.tests_run - self.tests_passed}")
        print(f"📈 Success Rate: {(self.tests_passed/self.tests_run)*100:.1f}%")
        
        if self.tests_passed == self.tests_run:
            print("\n🎉 All tests passed!")
            return True
        else:
            print(f"\n⚠️  {self.tests_run - self.tests_passed} test(s) failed")
            print("\nFailed tests:")
            for result in self.test_results:
                if result['status'] == 'FAILED':
                    print(f"   - {result['test']}: {result['details']}")
            return False

def main():
    tester = SupportTicketAPITester()
    success = tester.run_all_tests()
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())