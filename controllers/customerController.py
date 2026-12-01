import pandas as pd

class customerDataValidatorModel:
    def __init__(self):
        self.expected_keys = ["customer_id", "user_id", "name", "surname", "city", "email", "phone", "password"]  #Expected required keys for customer data
    
    def validate(self, customer_data):
        # Perform validation logic here
        for key in self.expected_keys:
                if key not in customer_data:
                    raise KeyError(f"Missing required key: {key}")

        if not isinstance(customer_data["customer_id"], int) or not isinstance(customer_data["user_id"], int):
            raise TypeError("customer_id/user_id must be integers")
        elif not isinstance(customer_data["name"], str) or not isinstance(customer_data["surname"], str) or not customer_data["name"].strip() or not customer_data["surname"].strip():
            raise ValueError("name/surname must be non-empty strings")
        elif not isinstance(customer_data["city"], str) or not customer_data["city"].strip():
            raise ValueError("city must be a non-empty string")
        elif not isinstance(customer_data["email"], str) or not customer_data["email"].strip():
            raise ValueError("email must be a non-empty string")
        elif not isinstance(customer_data["phone"], int) or len(str(customer_data["phone"])) != 11:
            raise ValueError("phone must be an 11-digit integer")


class customerDataValidatorView:
    def __init__(self):
        pass

    def validate(self, customer_data, type_):
        # Perform validation logic here
        if type_ == "customer_id":
            if not isinstance(customer_data, int):
                raise TypeError("customer_id must be an integer")
        elif type_ == "user_id":
            if not isinstance(customer_data, int):
                raise TypeError("user_id must be an integer")
        else:
            raise ValueError("Invalid type specified for validation")

        
        
class CustomerController:
    def __init__(self):
        self.validatorModel = customerDataValidatorModel()
        self.validatorView = customerDataValidatorView()
        pass

    def create_customer(self, customer_data):
        # Validate customer data
        self.validatorModel.validate(customer_data)
        # Model.add(customer_data)
        pass

    def return_customer_data(self, data,type_):
        # Validate customer ID
        self.validatorModel.validate(data,type_)
        # return Model.get(customer_id)
        pass