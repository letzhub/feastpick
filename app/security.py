"""PIN gate, request limits, and text cleaning. No secrets in logs."""
from __future__ import annotations

import hashlib
import hmac
import os
import re
import time
from collections import defaultdict, deque
from pathlib import Path

PIN_RE = re.compile(r"^[A-Za-z0-9]{4,12}$")
WEAK_PINS = {
    "0000", "1111", "2222", "1234", "12345", "123456", "12345678",
    "password", "feast", "feastpick", "000000", "111111", "1212",
}
GATE_TTL = 12 * 60 * 60
_UNLOCK_WINDOW = 600
_UNLOCK_MAX = 8
_WRITE_WINDOW = 60
_WRITE_MAX = 40

_unlock_hits: dict[str, deque[float]] = defaultdict(deque)
_write_hits: dict[str, deque[float]] = defaultdict(deque)


def clean_text(value: str, max_len: int, *, allow_newlines: bool = False) -> str:
    out = []
    for ch in value or "":
        o = ord(ch)
        if ch in ("\n", "\r") and allow_newlines:
            out.append("\n")
            continue
        if o < 32 or o == 127:
            continue
        out.append(ch)
    text = " ".join("".join(out).split()) if not allow_newlines else "".join(out).strip()
    return text[:max_len]


def validate_pin(raw: str | None) -> str:
    pin = (raw or "").strip()
    if not pin:
        return ""
    if not PIN_RE.fullmatch(pin) or pin.lower() in WEAK_PINS:
        raise ValueError("PIN must be 4 to 12 letters or digits, and not a common guess")
    return pin


def hash_pin(pin: str) -> str:
    salt = os.urandom(16)
    digest = hashlib.scrypt(pin.encode("utf-8"), salt=salt, n=2**14, r=8, p=1, dklen=32)
    return f"{salt.hex()}${digest.hex()}"


def check_pin(pin: str, stored: str | None) -> bool:
    if not stored or "$" not in stored:
        return False
    salt_hex, digest_hex = stored.split("$", 1)
    try:
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)
    except ValueError:
        return False
    got = hashlib.scrypt(pin.encode("utf-8"), salt=salt, n=2**14, r=8, p=1, dklen=32)
    return hmac.compare_digest(got, expected)


def _secret_path() -> Path:
    data = Path(os.environ.get("FEASTPICK_DATA", "/app/data"))
    data.mkdir(parents=True, exist_ok=True)
    return data / ".gate_secret"


def gate_secret() -> bytes:
    env = (os.environ.get("FEASTPICK_SECRET") or "").strip()
    if env:
        return hashlib.sha256(env.encode("utf-8")).digest()
    path = _secret_path()
    if path.is_file():
        raw = path.read_bytes().strip()
        if len(raw) >= 32:
            return raw
    raw = os.urandom(32)
    path.write_bytes(raw)
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass
    return raw


def issue_gate(event_id: str, now: float | None = None) -> str:
    exp = int((now if now is not None else time.time()) + GATE_TTL)
    payload = f"{event_id}.{exp}".encode("utf-8")
    sig = hmac.new(gate_secret(), payload, hashlib.sha256).hexdigest()
    return payload.decode("ascii") + "." + sig


def verify_gate(token: str | None, event_id: str, now: float | None = None) -> bool:
    if not token or token.count(".") != 2:
        return False
    eid, exp_s, sig = token.split(".", 2)
    if eid != event_id:
        return False
    try:
        exp = int(exp_s)
    except ValueError:
        return False
    if exp < int(now if now is not None else time.time()):
        return False
    payload = f"{eid}.{exp}".encode("utf-8")
    expected = hmac.new(gate_secret(), payload, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, sig)


def _allow(bucket: dict[str, deque[float]], key: str, window: int, limit: int) -> bool:
    now = time.time()
    q = bucket[key]
    while q and q[0] < now - window:
        q.popleft()
    if len(q) >= limit:
        return False
    q.append(now)
    return True


def allow_unlock(ip: str, event_id: str) -> bool:
    return _allow(_unlock_hits, f"{ip}|{event_id}", _UNLOCK_WINDOW, _UNLOCK_MAX)


def allow_write(ip: str) -> bool:
    return _allow(_write_hits, ip or "unknown", _WRITE_WINDOW, _WRITE_MAX)
