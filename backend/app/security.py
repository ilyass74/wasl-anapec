import hashlib
import hmac
import secrets


def hash_password(password):
    salt = secrets.token_hex(16)
    key = hashlib.scrypt(password.encode(), salt=salt.encode(), n=16384, r=8, p=1).hex()
    return salt + "." + key


def verify(password, stored):
    salt, key = stored.split(".")
    actual = hashlib.scrypt(
        password.encode(), salt=salt.encode(), n=16384, r=8, p=1
    ).hex()
    return hmac.compare_digest(actual, key)


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()
