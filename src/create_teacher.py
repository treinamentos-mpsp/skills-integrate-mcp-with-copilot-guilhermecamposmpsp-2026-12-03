import argparse
import getpass
import hashlib
import json
import os
from pathlib import Path
import secrets

from app import PASSWORD_ITERATIONS


def main():
    parser = argparse.ArgumentParser(description="Create a teacher login")
    parser.add_argument("username")
    args = parser.parse_args()
    if not args.username.strip():
        parser.error("Username cannot be empty")

    teachers_file = Path(os.environ.get("TEACHERS_FILE", Path(__file__).parent / "teachers.json"))
    teachers = json.loads(teachers_file.read_text(encoding="utf-8")) if teachers_file.exists() else {}
    if args.username in teachers:
        parser.error("Username already exists")

    password = getpass.getpass("Password: ")
    if len(password) < 12:
        parser.error("Password must contain at least 12 characters")
    if password != getpass.getpass("Confirm password: "):
        parser.error("Passwords do not match")

    salt = secrets.token_bytes(16)
    password_hash = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PASSWORD_ITERATIONS)
    teachers[args.username] = {"salt": salt.hex(), "password_hash": password_hash.hex()}
    descriptor = os.open(teachers_file, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as file:
        os.fchmod(file.fileno(), 0o600)
        json.dump(teachers, file, indent=2)
    print("Teacher account created.")


if __name__ == "__main__":
    main()