import os
import hashlib
from typing import Tuple

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.backends import default_backend


def ensure_keys(private_key_path: str, public_key_path: str) -> Tuple[object, object]:
    """Načíta alebo vygeneruje pár RSA kľúčov."""
    if not os.path.exists(private_key_path) or not os.path.exists(public_key_path):
        return generate_keys(private_key_path, public_key_path)
    return load_keys(private_key_path, public_key_path)


def generate_keys(private_path: str, public_path: str):
    """Vygeneruje nové RSA kľúče a uloží ich na disk."""
    private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048,
        backend=default_backend()
    )
    public_key = private_key.public_key()

    with open(private_path, "wb") as f:
        f.write(private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption()
        ))

    with open(public_path, "wb") as f:
        f.write(public_key.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo
        ))

    return private_key, public_key


def load_keys(private_path: str, public_path: str):
    """Načíta existujúce RSA kľúče."""
    with open(private_path, "rb") as f:
        private_key = serialization.load_pem_private_key(
            f.read(),
            password=None,
            backend=default_backend()
        )

    with open(public_path, "rb") as f:
        public_key = serialization.load_pem_public_key(
            f.read(),
            backend=default_backend()
        )

    return private_key, public_key


def sha256(data: bytes) -> str:
    """Vráti SHA-256 hash v hex formáte."""
    return hashlib.sha256(data).hexdigest()


def sign_data(private_key, data: bytes) -> bytes:
    """Podpíše dáta privátnym RSA kľúčom."""
    return private_key.sign(
        data,
        padding.PKCS1v15(),
        hashes.SHA256()
    )


def verify_signature(public_key, data: bytes, signature: bytes) -> bool:
    """Overí RSA podpis."""
    try:
        public_key.verify(
            signature,
            data,
            padding.PKCS1v15(),
            hashes.SHA256()
        )
        return True
    except Exception:
        return False
