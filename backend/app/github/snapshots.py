import base64
import binascii
import re

from backend.app.github.errors import GitHubError

SHA_PATTERN = re.compile(r"[0-9a-f]{40}")


def decode_source(data) -> str:
    if (not isinstance(data, dict) or data.get("encoding") != "base64" or type(data.get("size")) is not int
            or not 0 <= data["size"] <= 100_000):
        raise GitHubError("Source is missing, unsupported or oversized")
    try:
        source = base64.b64decode(data["content"].replace("\n", ""), validate=True)
        if len(source) != data["size"]:
            raise GitHubError("Source size does not match GitHub metadata")
        return source.decode("utf-8")
    except (AttributeError, KeyError, UnicodeError, ValueError, binascii.Error):
        raise GitHubError("Invalid GitHub source response") from None
