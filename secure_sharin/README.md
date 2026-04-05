# SecureShare

SecureShare is a Django-based secure file sharing platform with:

- bcrypt-backed authentication hashing
- AES-grade Fernet encryption for uploaded files at rest
- expiring share links
- self-destruct download limits
- password-protected downloads
- access logging with temporary cooldown after repeated failures

## Run locally

1. Install dependencies:
   `python -m pip install -r requirements.txt`
2. Apply migrations:
   `python manage.py migrate`
3. Start the server:
   `python manage.py runserver`

Then open `http://127.0.0.1:8000/`.
