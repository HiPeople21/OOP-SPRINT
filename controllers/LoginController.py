import save_customers from models.customer

class roles():
    def __init__(self, customer_id, password):
        self.customer_id = customer_id
        self.password = password

    def getUserName(self):
        return self.customer_id
   
    def getPassword(self):
        return self.password
    # setters

    def setUserName(self, customer_id):
        self.customer_id = customer_id
        # store data to database
        save_customers(self)
    def setPassword(self, password):
        self.password = password
        # store data to database
        save_customers(self)  
    
    
ThisCustmer = roles("Dylan", "Zyd12321")
print(roles.getUserName(ThisCustmer))


