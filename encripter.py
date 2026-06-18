# encriptar.py  ──  corre este script sempre que tiveres uma nova API key
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import base64, os

api_key     = input("Cola a tua nova API key: ").strip()
access_key  = input("Escolhe uma chave de acesso (password): ").strip()

# Gera um sal aleatório
salt = os.urandom(16)

# Deriva a chave de encriptação a partir da tua password + sal
kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=100000)
key = base64.urlsafe_b64encode(kdf.derive(access_key.encode()))

# Encripta a API key
encrypted = Fernet(key).encrypt(api_key.encode())

print("\n── Copia estes dois valores para o deepseek_chat.py ──")
print(f'\nSALT = base64.b64decode("{base64.b64encode(salt).decode()}")')
print(f'\nENCRYPTED_API_KEY = b"{encrypted.decode()}"')