import pymysql
import streamlit as st


def _conn():
    s = st.secrets["mysql"]
    return pymysql.connect(
        host=s["host"], port=int(s.get("port", 3306)), user=s["user"], password=s["password"],
        database=s["database"], charset="utf8mb4", cursorclass=pymysql.cursors.DictCursor, autocommit=True,
    )


def query(sql, args=()):
    conn = _conn()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, args)
            return cur.fetchall()
    finally:
        conn.close()


def execute(sql, args=()):
    conn = _conn()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, args)
            return cur.lastrowid
    finally:
        conn.close()
