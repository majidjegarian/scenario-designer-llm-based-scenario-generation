"""Password login against a PostgreSQL users table; passwords are stored as salted PBKDF2 hashes."""

from __future__ import annotations

import argparse
import getpass
import hashlib
import hmac
import os
import secrets

ITERATIONS = 600_000


def hash_password(password: str, iterations: int = ITERATIONS) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), iterations).hex()
    return f"pbkdf2_sha256${iterations}${salt}${digest}"


def check_password(password: str, stored: str) -> bool:
    try:
        algorithm, iterations, salt, digest = stored.split("$")
    except ValueError:
        return False
    if algorithm != "pbkdf2_sha256":
        return False
    candidate = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), int(iterations)).hex()
    return hmac.compare_digest(candidate, digest)


def auth_enabled() -> bool:
    return bool(os.getenv("DB_NAME"))


def get_connection():
    import psycopg2

    return psycopg2.connect(
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5432"),
    )


def verify_user(email: str, password: str, connect=get_connection) -> dict | None:
    """Return {'id', 'email', 'name'} if the credentials are valid, else None."""
    conn = connect()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT id, email, name, password_hash FROM users WHERE email = %s", (email,))
            row = cur.fetchone()
    finally:
        conn.close()
    if row and check_password(password, row[3]):
        return {"id": row[0], "email": row[1], "name": row[2]}
    return None


def add_user(email: str, name: str, password: str, connect=get_connection) -> None:
    conn = connect()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO users (email, name, password_hash) VALUES (%s, %s, %s)",
                (email, name, hash_password(password)),
            )
        conn.commit()
    finally:
        conn.close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Add a user to the chatbot database.")
    parser.add_argument("email")
    parser.add_argument("name")
    args = parser.parse_args(argv)
    password = getpass.getpass("Password: ")
    add_user(args.email, args.name, password)
    print(f"Added {args.email}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
