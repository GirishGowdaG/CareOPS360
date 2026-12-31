"""One-time provisioning under the Windows user running the publisher."""

import hashlib
import secrets

from deployment.client import HOME, store


def main():
    if (HOME / "demo-logins.bin").exists():
        raise FileExistsError("Demo credentials already exist")
    passwords = {}
    verifiers = {}
    for role in ("admin", "staff", "patient"):
        password = secrets.token_urlsafe(18)
        salt = secrets.token_bytes(16)
        passwords[role] = password
        verifiers[role] = {
            "salt": salt.hex(),
            "hash": hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 600000).hex(),
        }
    store("demo-logins.bin", {"passwords": passwords, "verifiers": verifiers})
    print("Created three protected demo accounts")


if __name__ == "__main__":
    main()
