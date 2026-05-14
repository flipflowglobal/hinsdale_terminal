"""
Ghost Keystore — AES-256-GCM encrypted secrets vault.

Stores private keys, API keys, and other secrets in an encrypted JSON file.
Master passphrase from GHOST_MASTER_KEY env var.
"""

import os
import json
import base64
import logging

logger = logging.getLogger("ghost.keystore")

try:
    from cryptography.fernet import Fernet
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
    HAVE_CRYPTOGRAPHY = True
except ImportError:
    HAVE_CRYPTOGRAPHY = False

try:
    from Crypto.Cipher import AES
    from Crypto.Hash import SHA256
    HAVE_PYCRYPTODOME = True
except ImportError:
    HAVE_PYCRYPTODOME = False


def _derive_key(passphrase, salt=None):
    if salt is None:
        salt = os.urandom(16)
    if HAVE_CRYPTOGRAPHY:
        kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=600000)
        key = base64.urlsafe_b64encode(kdf.derive(passphrase.encode()))
        return key, salt
    return passphrase.encode().ljust(32)[:32], salt


class Keystore:
    def __init__(self, path=None):
        self._data = {}
        self._path = path

    @classmethod
    def create(cls, path, passphrase):
        ks = cls(path)
        salt = os.urandom(16)
        ks._data = {"salt": base64.b64encode(salt).decode(), "secrets": {}}
        ks._passphrase = passphrase
        ks._salt = salt
        ks.save()
        return ks

    @classmethod
    def load(cls, path, passphrase):
        ks = cls(path)
        with open(path) as f:
            raw = json.load(f)
        ks._data = raw
        ks._passphrase = passphrase
        ks._salt = base64.b64decode(raw["salt"])
        ks._decrypt_all()
        return ks

    def _encrypt_all(self):
        if HAVE_CRYPTOGRAPHY:
            key, _ = _derive_key(self._passphrase, self._salt)
            f = Fernet(key)
            encrypted = {}
            for k, v in self._data.get("secrets", {}).items():
                encrypted[k] = f.encrypt(json.dumps(v).encode()).decode()
            self._data["secrets"] = encrypted
        elif HAVE_PYCRYPTODOME:
            key, _ = _derive_key(self._passphrase, self._salt)
            encrypted = {}
            for k, v in self._data.get("secrets", {}).items():
                cipher = AES.new(key[:32], AES.MODE_GCM)
                ct, tag = cipher.encrypt_and_digest(json.dumps(v).encode())
                encrypted[k] = base64.b64encode(cipher.nonce + tag + ct).decode()
            self._data["secrets"] = encrypted
        else:
            raise RuntimeError("No crypto backend (install cryptography or pycryptodome)")

    def _decrypt_all(self):
        if HAVE_CRYPTOGRAPHY:
            key, _ = _derive_key(self._passphrase, self._salt)
            f = Fernet(key)
            decrypted = {}
            for k, v in self._data.get("secrets", {}).items():
                decrypted[k] = json.loads(f.decrypt(v.encode()))
            self._data["secrets"] = decrypted
        elif HAVE_PYCRYPTODOME:
            key, _ = _derive_key(self._passphrase, self._salt)
            decrypted = {}
            for k, v in self._data.get("secrets", {}).items():
                raw = base64.b64decode(v)
                nonce, tag, ct = raw[:16], raw[16:32], raw[32:]
                cipher = AES.new(key[:32], AES.MODE_GCM, nonce=nonce)
                decrypted[k] = json.loads(cipher.decrypt_and_verify(ct, tag).decode())
            self._data["secrets"] = decrypted
        else:
            raise RuntimeError("No crypto backend (install cryptography or pycryptodome)")

    def get(self, key, default=None):
        return self._data.get("secrets", {}).get(key, default)

    def set(self, key, value):
        if "secrets" not in self._data:
            self._data["secrets"] = {}
        self._data["secrets"][key] = value

    def all_keys(self):
        return list(self._data.get("secrets", {}).keys())

    def save(self, path=None):
        out_path = path or self._path
        if not out_path:
            raise ValueError("No path specified")
        original = dict(self._data.get("secrets", {}))
        self._encrypt_all()
        with open(out_path, "w") as f:
            json.dump(self._data, f)
        self._data["secrets"] = original
        logger.info("Keystore saved: %s", out_path)

    def export_env(self, prefix="KEYSTORE_"):
        """Export decrypted secrets as env vars with prefix."""
        for k, v in self._data.get("secrets", {}).items():
            os.environ[f"{prefix}{k}"] = str(v)
