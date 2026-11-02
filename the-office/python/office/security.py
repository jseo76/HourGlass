"""Owner password: PBKDF2-SHA256, stdlib only. Required to change caps, bypass limits, approve big sweeps."""
import base64
import hashlib
import hmac
import json
import os

from . import config

ITERATIONS = 200_000


class PasswordRequired(PermissionError):
    pass


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, ITERATIONS)
    return f"pbkdf2${ITERATIONS}${base64.b64encode(salt).decode()}${base64.b64encode(dk).decode()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        _, iters, salt, dk = stored.split("$")
    except (ValueError, AttributeError):
        return False
    calc = hashlib.pbkdf2_hmac("sha256", (password or "").encode(), base64.b64decode(salt), int(iters))
    return hmac.compare_digest(calc, base64.b64decode(dk))


def set_owner_password(password: str) -> None:
    config.DATA.mkdir(parents=True, exist_ok=True)
    (config.DATA / "owner.json").write_text(json.dumps({"password_hash": hash_password(password)}))


def require(password: str) -> None:
    if not verify_password(password, config.owner_password_hash()):
        raise PasswordRequired("Owner password required or incorrect.")
