import save_customers from models.customer

class Customer:

    def __init__(
        self,
        customer_id,
        user_id=None,
        name="",
        surname="",
        city="",
        email="",
        phone="",
        password=""
    ):
        self.customer_id = customer_id
        self.user_id = user_id
        self.name = name
        self.surname = surname
        self.city = city
        self.email = email
        self.phone = phone
        self.password = password

    @property
    def username(self):
        return self.name

    @username.setter
    def username(self, value):
        self.name = value

    @property
    def password(self):
        return self._password

    @password.setter
    def password(self, value):
        self._password = value
    
ThisCustmer = roles("Dylan", "Zyd12321")
print(roles.getUserName(ThisCustmer))


