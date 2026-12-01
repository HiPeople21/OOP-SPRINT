import pandas as pd

class customerDataValidator:
    def __init__(self):
        pass

    def validate(self, customer_data):
        if not isinstance(customer_data, dict):
            raise TypeError("Customer data must be a dictionary.")
        elif not isinstance(customer_data.get("name"), str):
            raise TypeError("Customer name must be a string.")
        elif not isinstance(customer_data.get("email"), str):
            raise TypeError("Customer email must be a string.")
        elif not isinstance(customer_data.get("age"), int) or customer_data.get("age") < 0 or isinstance(customer_data.get("age"), bool):
            raise TypeError("Customer age must be a non-negative integer.")
        elif not customer_data.get("email").count("@") == 1 or not customer_data.get("email").count(".") >= 1:
            raise ValueError("Customer email must be a valid email address.")
        elif not customer_data.get("name").strip() or not customer_data.get("email").strip() or not customer_data.get("age"):
            raise ValueError("Customer name, email, and age cannot be empty.")
        elif not customer_data.get("email").strip():
            raise ValueError("Customer email cannot be empty.")
        
        
        
class CustomerController:
    def __init__(self):
        self.validator = customerDataValidator()
        pass

    def create_customer(self, customer_data):
        # Validate customer data
        self.validator.validate(customer_data)
        # Model.add(customer_data)
        pass

    def return_customer_data(self, customer_id):
        # Validate customer ID
        self.validator.validate({"id": customer_id})
        # return Model.get(customer_id)
        pass