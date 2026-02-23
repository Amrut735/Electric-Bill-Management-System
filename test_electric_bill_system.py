import unittest
from electric_bill_system import (
    validate_email,
    validate_phone,
    ValidationError,
    ElectricBillManagement
)
import tkinter as tk
import os

class TestElectricBillSystem(unittest.TestCase):
    def setUp(self):
        """Set up test environment."""
        # Create test files
        self.test_files = {
            'customers.txt': '',
            'bills.txt': '',
            'receipts.txt': ''
        }
        for file, content in self.test_files.items():
            with open(file, 'w') as f:
                f.write(content)

    def tearDown(self):
        """Clean up test environment."""
        # Remove test files
        for file in self.test_files:
            if os.path.exists(file):
                os.remove(file)
        # Remove log file
        if os.path.exists('electric_bill_system.log'):
            os.remove('electric_bill_system.log')

    def test_validate_email(self):
        """Test email validation."""
        # Valid emails
        self.assertTrue(validate_email('test@example.com'))
        self.assertTrue(validate_email('user.name@domain.co.uk'))
        
        # Invalid emails
        self.assertFalse(validate_email('invalid.email'))
        self.assertFalse(validate_email('@domain.com'))
        self.assertFalse(validate_email('user@.com'))

    def test_validate_phone(self):
        """Test phone number validation."""
        # Valid phone numbers
        self.assertTrue(validate_phone('1234567890'))
        self.assertTrue(validate_phone('+1234567890'))
        
        # Invalid phone numbers
        self.assertFalse(validate_phone('123'))
        self.assertFalse(validate_phone('abc1234567'))
        self.assertFalse(validate_phone(''))

    def test_customer_data_validation(self):
        """Test customer data validation."""
        root = tk.Tk()
        app = ElectricBillManagement(root)
        
        # Test valid data
        valid_data = {
            'customer_id': 'CUST001',
            'name': 'John Doe',
            'address': '123 Main St',
            'phone': '1234567890',
            'email': 'john@example.com'
        }
        
        # Test invalid data
        invalid_data = {
            'customer_id': 'CUST 001',  # Contains space
            'name': '',
            'address': '123 Main St',
            'phone': '123',  # Too short
            'email': 'invalid.email'
        }
        
        # Test validation
        try:
            app.validate_customer_data(valid_data)
        except ValidationError:
            self.fail("Valid data raised ValidationError")
            
        with self.assertRaises(ValidationError):
            app.validate_customer_data(invalid_data)
        
        root.destroy()

if __name__ == '__main__':
    unittest.main()
