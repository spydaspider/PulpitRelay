from getpass import getpass
from auth_database import authenticate_user

username = input('Username: ')
password = getpass('Password: ')
user = authenticate_user(username, password)

print(user if user else 'Invalid username or password')