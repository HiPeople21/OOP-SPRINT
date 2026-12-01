
class roles:
    def __init__(self, UserID, Password):
        self.UserID = UserID
        self.UserID = Password
    
    @property
    def getUserName(self):
        return self.UserID
    
    @setter


def main():
    print("==================Welcome to A & A Bank(tm)==================")
    print("Login or sign up?")
    flag = 0
    while flag == 0:
        ThisInput = input(str(""))
        if ThisInput == "Login":
            print("")
            flag = 1
        elif ThisInput == "Sign up":
            print("")
            flag = 1
        else:
            print("Invalid input, please input Login/Sign up.")

    if ThisInput == "Login":
        print("==================Please input your UserName==================")
    
    return None

    
        
        
        
ThisCustmer = roles("Dylan", "Zyd12321")
    