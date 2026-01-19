from werkzeug.security import generate_password_hash, check_password_hash

# Test password hashing
password = "testpassword123"
hashed = generate_password_hash(password)
print(f"Original password: {password}")
print(f"Hashed password: {hashed}")

# Test verification
is_correct = check_password_hash(hashed, password)
print(f"Password verification (correct): {is_correct}")

# Test with wrong password
is_wrong = check_password_hash(hashed, "wrongpassword")
print(f"Password verification (wrong): {is_wrong}")