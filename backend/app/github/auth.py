import base64
import json
import os
import subprocess
import time

from backend.app.github.errors import GitHubError


def jwt_segment(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).decode().rstrip("=")


def app_jwt(app_id: str, private_key_path: str) -> str:
    now = int(time.time())
    header = jwt_segment(b'{"alg":"RS256","typ":"JWT"}')
    claims = jwt_segment(json.dumps({"iss": app_id, "iat": now - 60, "exp": now + 480}).encode())
    signed = f"{header}.{claims}"
    try:
        result = subprocess.run(
            [os.environ.get("OPENSSL_EXECUTABLE", "openssl"), "dgst", "-sha256", "-sign", private_key_path],
            input=signed.encode(), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=5, check=True,
        )
    except (OSError, subprocess.SubprocessError):
        raise GitHubError("GitHub App signing failed") from None
    return f"{signed}.{jwt_segment(result.stdout)}"
