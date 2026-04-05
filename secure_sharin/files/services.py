import base64
import hashlib
import os
import uuid

from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings


def _build_fernet():
    digest = hashlib.sha256(settings.SECRET_KEY.encode('utf-8')).digest()
    key = base64.urlsafe_b64encode(digest)
    return Fernet(key)


def _storage_path(filename):
    storage_dir = settings.SECURE_FILE_STORAGE_DIR
    storage_dir.mkdir(parents=True, exist_ok=True)
    return storage_dir / filename


def encrypt_and_store_uploaded_file(uploaded_file):
    encrypted_filename = f'{uuid.uuid4().hex}.bin'
    encrypted_payload = _build_fernet().encrypt(uploaded_file.read())
    storage_path = _storage_path(encrypted_filename)
    with open(storage_path, 'wb') as destination:
        destination.write(encrypted_payload)
    return encrypted_filename


def encrypted_file_exists(encrypted_filename):
    return _storage_path(encrypted_filename).exists()


def decrypt_file_contents(encrypted_filename):
    storage_path = _storage_path(encrypted_filename)
    with open(storage_path, 'rb') as stored_file:
        encrypted_payload = stored_file.read()
    try:
        return _build_fernet().decrypt(encrypted_payload)
    except InvalidToken as exc:
        raise ValueError('Unable to decrypt file payload.') from exc


def delete_encrypted_file(encrypted_filename):
    storage_path = _storage_path(encrypted_filename)
    if storage_path.exists():
        os.remove(storage_path)
