import jwt
import datetime
import hashlib

# SECRET KEY
SECRET_KEY = "my_super_secret_dev_key"
ALGORITHM = "HS256"

# --- PASSWORD UTILS (Switched to SHA256 for Stability) ---
def hash_password(plain_password):
    # Standard SHA256 hashing
    return hashlib.sha256(plain_password.encode('utf-8')).hexdigest()

def verify_password(plain_password, hashed_password):
    # Hash the input and compare with stored hash
    input_hash = hashlib.sha256(plain_password.encode('utf-8')).hexdigest()
    return input_hash == hashed_password

# --- TOKEN UTILS ---
def generate_token(user_id, role):
    payload = {
        "sub": user_id,
        "role": role,
        "exp": datetime.datetime.utcnow() + datetime.timedelta(hours=24)
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

def decode_token(token):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except Exception:
        return None