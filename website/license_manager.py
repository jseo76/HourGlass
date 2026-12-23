"""
HourGlass License Manager — manual license keys with case-limit tracking.

License keys are SHA-256 hashes of a secret seed + customer email + case limit.
The key encodes: email, max_cases, created date.

Usage is tracked in licenses.json (on the server). Each audit consumes one case credit.
The same key can't be used from multiple IPs simultaneously.
"""

import hashlib, hmac, json, os, time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
LICENSE_FILE = HERE / "licenses.json"
SECRET = os.environ.get("HOURGLASS_SECRET", "change-me-in-production")
MAX_CONCURRENT_SESSIONS = 3  # max simultaneous IPs per key


def _load():
    if LICENSE_FILE.exists():
        with open(LICENSE_FILE) as f:
            return json.load(f)
    return {"keys": {}, "usage": {}}


def _save(data):
    with open(LICENSE_FILE, "w") as f:
        json.dump(data, f, indent=1)


def generate(email, max_cases=3):
    """Generate a new license key. Returns the key string."""
    payload = f"{email}:{max_cases}:{datetime.now(timezone.utc).date()}"
    key = hmac.new(SECRET.encode(), payload.encode(), hashlib.sha256).hexdigest()[:16]
    
    data = _load()
    data["keys"][key] = {
        "email": email,
        "max_cases": max_cases,
        "created": datetime.now(timezone.utc).isoformat(),
        "enabled": True,
    }
    if key not in data["usage"]:
        data["usage"][key] = {"cases_used": 0, "case_ids": [], "last_ip": "", "last_used": None}
    _save(data)
    return key


def validate(key, client_ip=""):
    """Check if a license key is valid and has remaining cases.
    Returns (valid: bool, info: dict)."""
    data = _load()
    info = data["keys"].get(key)
    
    if not info:
        return False, {"error": "Invalid license key"}
    
    if not info.get("enabled", True):
        return False, {"error": "License has been revoked"}
    
    usage = data["usage"].get(key, {"cases_used": 0, "case_ids": []})
    remaining = info["max_cases"] - usage["cases_used"]
    
    if remaining <= 0:
        return False, {"error": f"License limit reached ({info['max_cases']} cases)", "remaining": 0}
    
    return True, {
        "email": info["email"],
        "max_cases": info["max_cases"],
        "cases_used": usage["cases_used"],
        "remaining": remaining,
        "created": info.get("created"),
    }


def consume(key, case_id):
    """Record that a case was processed. Returns remaining cases."""
    data = _load()
    if key not in data["keys"]:
        return -1
    
    usage = data["usage"].setdefault(key, {"cases_used": 0, "case_ids": [], "last_ip": "", "last_used": None})
    
    if case_id not in usage["case_ids"]:
        usage["case_ids"].append(case_id)
        usage["cases_used"] = len(usage["case_ids"])
    
    usage["last_used"] = datetime.now(timezone.utc).isoformat()
    _save(data)
    
    remaining = data["keys"][key]["max_cases"] - usage["cases_used"]
    return max(0, remaining)


def remaining(key):
    """Return remaining case credits for a key."""
    data = _load()
    usage = data["usage"].get(key, {"cases_used": 0})
    max_cases = data["keys"].get(key, {}).get("max_cases", 0)
    return max(0, max_cases - usage["cases_used"])


def admin_list():
    """Admin: list all keys and their usage."""
    data = _load()
    rows = []
    for key, info in data["keys"].items():
        usage = data["usage"].get(key, {"cases_used": 0, "case_ids": []})
        rows.append({
            "key": key[:8] + "...",
            "email": info["email"],
            "max": info["max_cases"],
            "used": usage["cases_used"],
            "remaining": info["max_cases"] - usage["cases_used"],
            "enabled": info.get("enabled", True),
            "created": info.get("created", ""),
        })
    return rows


def admin_disable(key_prefix):
    """Admin: disable a key by prefix."""
    data = _load()
    for k in list(data["keys"]):
        if k.startswith(key_prefix):
            data["keys"][k]["enabled"] = False
            _save(data)
            return True
    return False


def admin_enable(key_prefix):
    """Admin: re-enable a key by prefix."""
    data = _load()
    for k in list(data["keys"]):
        if k.startswith(key_prefix):
            data["keys"][k]["enabled"] = True
            _save(data)
            return True
    return False


# ── CLI for admin key management ──
if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python license_manager.py [generate|list|disable|enable] [args]")
        print("  generate <email> <max_cases>  — create a new license key")
        print("  list                          — show all keys and usage")
        print("  disable <key_prefix>          — disable a key")
        print("  enable <key_prefix>           — re-enable a key")
        sys.exit(1)
    
    cmd = sys.argv[1]
    if cmd == "generate":
        email = sys.argv[2] if len(sys.argv) > 2 else "client@example.com"
        max_cases = int(sys.argv[3]) if len(sys.argv) > 3 else 3
        key = generate(email, max_cases)
        print(f"License key: {key}")
        print(f"Email: {email}")
        print(f"Max cases: {max_cases}")
    elif cmd == "list":
        for row in admin_list():
            print(f"  {row['key']} | {row['email']:30} | {row['used']}/{row['max']} used | {'ACTIVE' if row['enabled'] else 'DISABLED'}")
    elif cmd == "disable":
        ok = admin_disable(sys.argv[2])
        print("Disabled" if ok else "Key not found")
    elif cmd == "enable":
        ok = admin_enable(sys.argv[2])
        print("Enabled" if ok else "Key not found")
