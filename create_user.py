import mysql.connector
import hashlib
import random
import string

DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "your_mysql_password",   # CHANGE THIS
    "database": "docchat"
}

def get_db():
    return mysql.connector.connect(**DB_CONFIG)

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def generate_password():
    return ''.join(random.choices(string.digits, k=6))

# ---------------- CREATE USER ----------------

def create_user(email):
    if not email.endswith("@gmail.com"):
        print("ERROR: Email must end with @gmail.com")
        return

    db = get_db()
    cursor = db.cursor()

    cursor.execute(
        "SELECT email FROM users WHERE email = %s",
        (email,)
    )

    if cursor.fetchone():
        print("ERROR: User already exists")
        cursor.close()
        db.close()
        return

    password = generate_password()

    cursor.execute(
        "INSERT INTO users (email, password_hash) VALUES (%s, %s)",
        (email, hash_password(password))
    )

    cursor.execute(
        "INSERT INTO employees (email, created_at) VALUES (%s, NOW())",
        (email,)
    )

    db.commit()
    cursor.close()
    db.close()

    print("\nUser created!")
    print(f"Email: {email}")
    print(f"Password: {password}")

# ---------------- CHANGE PASSWORD ----------------

def change_password(email):
    db = get_db()
    cursor = db.cursor()

    cursor.execute(
        "SELECT email FROM users WHERE email = %s",
        (email,)
    )

    if not cursor.fetchone():
        print("ERROR: User not found")
        cursor.close()
        db.close()
        return

    password = generate_password()

    cursor.execute(
        "UPDATE users SET password_hash = %s WHERE email = %s",
        (hash_password(password), email)
    )

    cursor.execute(
        "UPDATE employees SET last_reset_at = NOW() WHERE email = %s",
        (email,)
    )

    db.commit()
    cursor.close()
    db.close()

    print("\nPassword changed!")
    print(f"Email: {email}")
    print(f"New Password: {password}")

# ---------------- DELETE USER ----------------

def delete_user(email):
    db = get_db()
    cursor = db.cursor()

    cursor.execute(
        "DELETE FROM users WHERE email = %s",
        (email,)
    )

    db.commit()
    cursor.close()
    db.close()

    print(f"User {email} deleted.")

# ---------------- LIST USERS ----------------

def list_users():
    db = get_db()
    cursor = db.cursor()

    cursor.execute(
        "SELECT email, created_at, last_reset_at FROM employees"
    )

    users = cursor.fetchall()

    cursor.close()
    db.close()

    if not users:
        print("No users found.")
        return

    print("\nEmployees")
    print("-" * 70)

    for email, created_at, last_reset_at in users:
        print(f"Email        : {email}")
        print(f"Created At   : {created_at}")
        print(f"Last Reset   : {last_reset_at}")
        print("-" * 70)

# ---------------- MENU ----------------

if __name__ == "__main__":
    print("=== DocChat User Manager ===")
    print("1. Create new user")
    print("2. Change user password")
    print("3. Delete user")
    print("4. List all users")

    choice = input("\nEnter choice (1/2/3/4): ").strip()

    if choice == "1":
        email = input("Enter employee email: ").strip()
        create_user(email)

    elif choice == "2":
        email = input("Enter employee email: ").strip()
        change_password(email)

    elif choice == "3":
        email = input("Enter employee email: ").strip()
        delete_user(email)

    elif choice == "4":
        list_users()

    else:
        print("Invalid choice")