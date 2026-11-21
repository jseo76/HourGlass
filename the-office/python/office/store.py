"""Tiny JSON-file state store. Swap for SQLite/Postgres when you outgrow it."""
import json
import threading

from . import config

_lock = threading.RLock()


def _file():
    return config.DATA / "state.json"


def load() -> dict:
    with _lock:
        f = _file()
        # Explicit utf-8: the platform default is cp1252 on Windows, which
        # mangles any non-ASCII agent or template text that gets stored.
        return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def save(state: dict) -> None:
    with _lock:
        config.DATA.mkdir(parents=True, exist_ok=True)
        tmp = _file().with_suffix(".tmp")
        tmp.write_text(json.dumps(state, indent=2, default=str))
        tmp.replace(_file())


def get(name: str, default):
    return load().get(name, default)


def put(name: str, value) -> None:
    with _lock:
        st = load()
        st[name] = value
        save(st)
