import pandas as pd

class roles:
    def __init__(self, UserID, Password):
        self.UserID = UserID
        self.UserID = Password
    
    @property
    def getUserName(self):
        return self.UserID
    @property
    def getPassword(self):
        return self.Password
    # setters
    @getUserName.setter
    def setUserName(self, UserID):
        self.UserID = UserID
    @getPassword.setter
    def setPassword(self, Password):
        self.Password = Password
    
    
ThisCustmer = roles("Dylan", "Zyd12321")
    