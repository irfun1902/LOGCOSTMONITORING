import hashlib
import hmac
import os

import streamlit as st

import db

ITER = 200_000


def hash_password(pw: str) -> str:
    salt = os.urandom(16)
    h = hashlib.pbkdf2_hmac("sha256", pw.encode(), salt, ITER)
    return f"pbkdf2_sha256${ITER}${salt.hex()}${h.hex()}"


def verify_password(pw: str, stored: str) -> bool:
    try:
        _, it, salt, h = stored.split("$")
        calc = hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt), int(it))
        return hmac.compare_digest(calc.hex(), h)
    except Exception:
        return False


def is_admin() -> bool:
    return bool(st.session_state.get("uid"))


def login(username: str, password: str) -> bool:
    rows = db.query("SELECT id, nama, password_hash FROM users WHERE username=%s", (username,))
    if rows and verify_password(password, rows[0]["password_hash"]):
        st.session_state["uid"] = rows[0]["id"]
        st.session_state["nama"] = rows[0]["nama"]
        return True
    return False


def logout():
    st.session_state.clear()
