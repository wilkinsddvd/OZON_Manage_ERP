"""Generate the single admin account and store only its password hash."""

from __future__ import annotations

import argparse
import base64
import hashlib
import re
import secrets
import string
from pathlib import Path


def encode(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).decode().rstrip("=")


def hash_password(password: str, iterations: int = 600_000) -> str:
    salt = secrets.token_bytes(24)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        salt,
        iterations,
    )
    return f"pbkdf2_sha256:{iterations}:{encode(salt)}:{encode(digest)}"


def generate_password(length: int = 24) -> str:
    alphabet = string.ascii_letters + string.digits + "!@#%_+-="
    while True:
        password = "".join(secrets.choice(alphabet) for _ in range(length))
        if (
            any(char.islower() for char in password)
            and any(char.isupper() for char in password)
            and any(char.isdigit() for char in password)
            and any(char in "!@#%_+-=" for char in password)
        ):
            return password


def update_env(path: Path, username: str, password_hash: str) -> None:
    lines = path.read_text("utf-8").splitlines() if path.exists() else []
    replacements = {
        "ADMIN_USERNAME": username,
        "ADMIN_PASSWORD": "",
        "ADMIN_PASSWORD_HASH": password_hash,
    }
    seen: set[str] = set()
    output: list[str] = []
    for line in lines:
        match = re.match(r"^([A-Z0-9_]+)=", line)
        if match and match.group(1) in replacements:
            key = match.group(1)
            output.append(f"{key}={replacements[key]}")
            seen.add(key)
        else:
            output.append(line)
    for key, value in replacements.items():
        if key not in seen:
            output.append(f"{key}={value}")
    path.write_text("\n".join(output).rstrip() + "\n", "utf-8")
    path.chmod(0o600)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--username", default="ozonadmin")
    parser.add_argument("--password", default=None)
    parser.add_argument("--env-file", default=".env")
    args = parser.parse_args()

    password = args.password or generate_password()
    password_hash = hash_password(password)
    env_path = Path(args.env_file).resolve()
    update_env(env_path, args.username, password_hash)
    print(f"ADMIN_USERNAME={args.username}")
    print(f"ADMIN_PASSWORD={password}")
    print(f"ENV_FILE={env_path}")
    print("密码明文未写入 .env，只保存 PBKDF2-SHA256 哈希。")


if __name__ == "__main__":
    main()
