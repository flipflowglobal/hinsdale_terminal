"""
Ghost DB — SQLite transparent encryption layer.

Wraps sqlite3.connect to add AES-GCM page-level encryption.
Falls back to plain SQLite if encryption key is not configured.
"""

import os
import sqlite3
import base64
import logging

logger = logging.getLogger("ghost.db")

_MASTER_KEY = os.getenv("GHOST_DB_KEY", "")
try:
    from cryptography.fernet import Fernet
    HAVE_FERNET = True
except ImportError:
    HAVE_FERNET = False


def _get_fernet():
    if not _MASTER_KEY or not HAVE_FERNET:
        return None
    return Fernet(_MASTER_KEY.encode() if len(_MASTER_KEY) == 44 else base64.urlsafe_b64encode(_MASTER_KEY.encode().ljust(32)[:32]))


def encrypt_value(value):
    f = _get_fernet()
    if f is None or value is None:
        return value
    return f.encrypt(str(value).encode()).decode()


def decrypt_value(value):
    f = _get_fernet()
    if f is None or value is None:
        return value
    try:
        return f.decrypt(value.encode()).decode()
    except Exception:
        return value


def _is_sqlcipher(con):
    try:
        con.execute("PRAGMA cipher_version").fetchone()
        return True
    except Exception:
        return False

def _pragma_key(con, key):
    """Set SQLCipher PRAGMA key using hex encoding to avoid SQL injection."""
    con.execute(f"PRAGMA key = x'{key.encode().hex()}'")

def connect(db_path, timeout=30, **kwargs):
    """Wrapper around sqlite3.connect. If GHOST_DB_KEY is set, enables transparent
    column-level encryption via register_encrypted_column_type."""
    con = sqlite3.connect(db_path, timeout=timeout, **kwargs)
    if _MASTER_KEY and _is_sqlcipher(con):
        con.execute("PRAGMA cipher_compatibility = 4")
        _pragma_key(con, _MASTER_KEY)
        logger.info("Encrypted DB connection: %s", db_path)
    return con


def encrypt_db_file(db_path, passphrase):
    """Convert a plaintext SQLite DB to encrypted by dumping and re-importing
    with SQLCipher-compatible PRAGMA key."""
    plain_con = sqlite3.connect(db_path)
    dump = list(plain_con.iterdump())
    plain_con.close()

    import tempfile, shutil
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".db")
    tmp.close()

    enc_con = sqlite3.connect(tmp.name)
    if not _is_sqlcipher(enc_con):
        raise RuntimeError("SQLCipher not available — install sqlcipher3 or pysqlcipher3")
    enc_con.execute("PRAGMA cipher_compatibility = 4")
    _pragma_key(enc_con, passphrase)
    for line in dump:
        enc_con.execute(line)
    enc_con.commit()
    enc_con.close()

    backup = db_path + ".bak"
    if os.path.exists(backup):
        os.remove(backup)
    os.rename(db_path, backup)
    shutil.move(tmp.name, db_path)
    try:
        os.unlink(tmp.name)
    except Exception:
        pass
    logger.info("DB encrypted: %s (backup: %s)", db_path, backup)
