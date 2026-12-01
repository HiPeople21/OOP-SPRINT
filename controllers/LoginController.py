

class roles():
    def __init__(self, UserID, Password):
        self.UserID = UserID
        self.UserID = Password
    
    def getUserName(self):
        return self.UserID
   
    def getPassword(self):
        return self.Password
    # setters

    def setUserName(self, UserID):
        self.UserID = UserID
    def setPassword(self, Password):
        self.Password = Password
    
    
ThisCustmer = roles("Dylan", "Zyd12321")
print(roles.getUserName(ThisCustmer))