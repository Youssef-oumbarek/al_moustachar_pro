import base64
import hashlib
import hmac
import json
import time

def b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b'=').decode('utf-8')

def b64url_decode(data: str) -> bytes:
    padding = '=' * (4 - (len(data) % 4)) if len(data) % 4 else ''
    return base64.urlsafe_b64decode((data + padding).encode('utf-8'))

def hs256_encode(payload: dict, secret: str) -> str:
    header = {"alg": "HS256", "typ": "JWT"}
    hdr_b64 = b64url_encode(json.dumps(header, separators=(',', ':')).encode('utf-8'))
    payload_b64 = b64url_encode(json.dumps(payload, separators=(',', ':'), default=str).encode('utf-8'))
    signing_input = f"{hdr_b64}.{payload_b64}".encode('utf-8')
    sig = hmac.new(secret.encode('utf-8'), signing_input, hashlib.sha256).digest()
    sig_b64 = b64url_encode(sig)
    return f"{hdr_b64}.{payload_b64}.{sig_b64}"

def hs256_decode(token: str, secret: str) -> dict:
    parts = token.split('.')
    if len(parts) != 3:
        raise ValueError("Invalid JWT token format")
    hdr_b64, payload_b64, sig_b64 = parts
    signing_input = f"{hdr_b64}.{payload_b64}".encode('utf-8')
    expected_sig = hmac.new(secret.encode('utf-8'), signing_input, hashlib.sha256).digest()
    actual_sig = b64url_decode(sig_b64)
    if not hmac.compare_digest(expected_sig, actual_sig):
        raise ValueError("Signature verification failed")
    payload = json.loads(b64url_decode(payload_b64).decode('utf-8'))
    exp = payload.get('exp')
    if exp and isinstance(exp, (int, float)) and time.time() > exp:
        raise ValueError("Token expired")
    return payload

tok = hs256_encode({"sub": "user-123", "role": "juriste", "exp": time.time() + 3600}, "my_secret")
print("Generated token:", tok)
dec = hs256_decode(tok, "my_secret")
print("Decoded token:", dec)
assert dec["sub"] == "user-123"
print("Standard HS256 JWT works 100%!")
