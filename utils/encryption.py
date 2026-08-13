# utils/encryption.py  (UPDATED & SAFE VERSION)
from Crypto.Cipher import AES
from Crypto.Random import get_random_bytes
from Crypto.Protocol.KDF import scrypt
import base64
import os
from dotenv import load_dotenv

# Load .env file (IMPORTANT!)
load_dotenv()

# Get key from .env, fallback to a default (for testing only)
ENCRYPTION_KEY_HEX = os.getenv("ENCRYPTION_KEY", "5c94e42a3f1a7b9c8d2e6f1a2b3c4d5e6f7a8b9c0d1e2f3a4b5c6d7e8f9a0b1c")

if len(ENCRYPTION_KEY_HEX) != 64:
    raise ValueError("ENCRYPTION_KEY must be 64 hex characters (32 bytes)")

KEY = bytes.fromhex(ENCRYPTION_KEY_HEX)

def encrypt(text):
    salt = get_random_bytes(16)
    private_key = scrypt(KEY, salt, 32, N=2**14, r=8, p=1)
    cipher = AES.new(private_key, AES.MODE_GCM)
    ciphertext, tag = cipher.encrypt_and_digest(text.encode('utf-8'))
    return base64.b64encode(salt + cipher.nonce + tag + ciphertext).decode('utf-8')

def decrypt(encrypted_text):
    data = base64.b64decode(encrypted_text)
    salt = data[:16]
    nonce = data[16:32]
    tag = data[32:48]
    ciphertext = data[48:]
    private_key = scrypt(KEY, salt, 32, N=2**14, r=8, p=1)
    cipher = AES.new(private_key, AES.MODE_GCM, nonce=nonce)
    plaintext = cipher.decrypt_and_verify(ciphertext, tag)
    return plaintext.decode('utf-8')