"""Create a local secret without overwriting .env or printing the secret."""

import os
import secrets
from pathlib import Path

path = Path(__file__).resolve().parents[1] / ".env"
try:
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
except FileExistsError:
    print(".env already exists; left unchanged")
else:
    with os.fdopen(fd, "w") as stream:
        stream.write(f"JWT_SECRET={secrets.token_urlsafe(48)}\n")
    print("Created .env with a new signing key")
