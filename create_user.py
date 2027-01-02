import sqlite3
from getpass import getpass
from auth_database import create_user

username = input('Username: ')
role = input('Role (operator/member): ').strip().lower()
password = getpass('Password: ')
confirm = getpass('Confirm password: ')

if password != confirm:
    print('Passwords do not match')
else:
    try:
        user_id = create_user(username, password, role)
        print(f'User created successfully. ID: {user_id}')
    except (ValueError, sqlite3.IntegrityError) as error:
        print(f'Could not create user: {error}')