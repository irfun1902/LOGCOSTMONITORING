"""Buat admin baru atau ganti password admin yang sudah ada.
Jalankan di server:  python buat_admin.py
"""
import getpass
import hashlib
import os
import sys

import pymysql

try:
    import tomllib
except ImportError:  # Python < 3.11
    import tomli as tomllib

ITER = 200_000


def hash_password(pw):
    salt = os.urandom(16)
    h = hashlib.pbkdf2_hmac("sha256", pw.encode(), salt, ITER)
    return f"pbkdf2_sha256${ITER}${salt.hex()}${h.hex()}"


with open(".streamlit/secrets.toml", "rb") as f:
    s = tomllib.load(f)["mysql"]

username = input("Username: ").strip()
nama = input("Nama lengkap: ").strip()
pw = getpass.getpass("Password (min. 8 karakter): ")
if len(username) < 3 or not nama or len(pw) < 8:
    sys.exit("Username min. 3 karakter, nama wajib diisi, password min. 8 karakter.")
if pw != getpass.getpass("Ulangi password: "):
    sys.exit("Password tidak sama.")

conn = pymysql.connect(host=s["host"], port=int(s.get("port", 3306)), user=s["user"], password=s["password"], database=s["database"], charset="utf8mb4", autocommit=True)
with conn.cursor() as cur:
    cur.execute(
        "INSERT INTO users (username, nama, password_hash) VALUES (%s,%s,%s) "
        "ON DUPLICATE KEY UPDATE nama=VALUES(nama), password_hash=VALUES(password_hash)",
        (username, nama, hash_password(pw)),
    )
conn.close()
print("Selesai. Admin siap dipakai.")
