import json
import os
import re
import time
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import HTTPRedirectHandler, Request, build_opener

from backend.app.github.auth import app_jwt
from backend.app.github.diff import validate_path
from backend.app.github.errors import GitHubError as GitHubError
from backend.app.github.errors import StaleRevision as StaleRevision
from backend.app.github.snapshots import SHA_PATTERN, decode_source


def publishing_enabled() -> bool:
    return os.getenv("GITHUB_PUBLISH_REVIEWS", "false").lower() == "true"


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def github_request(method, path, token, body=None):
    request = Request(
        "https://api.github.com" + path, method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
                 "X-GitHub-Api-Version": "2026-03-10", "Content-Type": "application/json",
                 "User-Agent": "multi-agent-pr-review"},
    )
    try:
        with build_opener(NoRedirect()).open(request, timeout=8) as response:
            data = response.read(8_000_001)
    except HTTPError as error:
        limited = error.code == 429 or (error.code == 403 and (
            error.headers.get("X-RateLimit-Remaining") == "0" or error.headers.get("Retry-After")))
        raise GitHubError(f"GitHub returned HTTP {error.code}", retryable=bool(limited or error.code >= 500)) from None
    except (URLError, OSError):
        raise GitHubError("GitHub request failed", retryable=True) from None
    if len(data) > 8_000_000:
        raise GitHubError("GitHub response exceeds size limit")
    try:
        return json.loads(data)
    except (ValueError, RecursionError):
        raise GitHubError("GitHub response is not valid JSON") from None


class GitHubClient:
    def __init__(self, token: str, call=github_request):
        self._token = token
        self._call = call
        self._deadline = time.monotonic() + 220

    @classmethod
    def for_run(cls, run):
        app_id = os.getenv("GITHUB_APP_ID", "")
        key = os.getenv("GITHUB_APP_PRIVATE_KEY_PATH", "")
        if not app_id.isascii() or not app_id.isdecimal() or not key:
            raise GitHubError("GitHub App credentials are unavailable")
        if publishing_enabled() and not re.fullmatch(r"[A-Za-z0-9-]+\[bot\]", os.getenv("GITHUB_APP_BOT_LOGIN", "")):
            raise GitHubError("GitHub App bot login is required for review publication")
        # Limit each installation token to the repository and permissions needed by this run.
        data = github_request(
            "POST", f"/app/installations/{run['installation_id']}/access_tokens", app_jwt(app_id, key),
            {"repository_ids": [run["repository_id"]], "permissions": {
                "contents": "read", "pull_requests": "write" if publishing_enabled() else "read",
            }},
        )
        if not isinstance(data, dict) or not isinstance(data.get("token"), str) or not data["token"]:
            raise GitHubError("GitHub did not return an installation token")
        return cls(data["token"])

    def _get(self, path: str):
        if time.monotonic() >= self._deadline:
            raise GitHubError("GitHub read budget exhausted")
        return self._call("GET", path, self._token)

    def _repository(self, run) -> str:
        repository = run["repository"]
        if not re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9_.-]+", repository) or repository.split("/")[1] in {".", ".."}:
            raise GitHubError("Invalid GitHub repository name")
        return f"/repos/{repository}"

    def assert_current(self, run) -> dict:
        metadata = self._get(f"{self._repository(run)}/pulls/{run['number']}")
        try:
            identity = (metadata["base"]["repo"]["id"], metadata["base"]["sha"], metadata["head"]["sha"])
            eligible = metadata["state"] == "open" and metadata["draft"] is False
        except (TypeError, KeyError):
            raise GitHubError("Invalid GitHub pull request metadata") from None
        if not eligible or identity != (run["repository_id"], run["base_sha"], run["head_sha"]):
            raise StaleRevision("Pull request revision or eligibility changed")
        return metadata

    def files(self, run, *, limit=100):
        # The files endpoint follows the live PR. Verify the revision on both sides of pagination.
        metadata = self.assert_current(run)
        count = metadata.get("changed_files")
        if type(count) is not int or count < 0:
            raise GitHubError("GitHub did not return a changed file count")
        files = []
        limit = min(limit, 3000)
        for page in range(1, (min(count, limit) + 99) // 100 + 1):
            response = self._get(f"{self._repository(run)}/pulls/{run['number']}/files?per_page=100&page={page}")
            if not isinstance(response, list) or len(response) > 100 or any(not isinstance(item, dict) for item in response):
                raise GitHubError("Invalid GitHub changed file response")
            files.extend(response)
            if len(response) < 100:
                break
        self.assert_current(run)
        files = files[:limit]
        limitations = [] if len(files) == count else [f"Received {len(files)} of {count} changed files"]
        return files, limitations

    def source(self, run, path: str) -> str:
        path = quote(validate_path(path), safe="/")
        data = self._get(f"{self._repository(run)}/contents/{path}?ref={run['head_sha']}")
        if not isinstance(data, dict) or data.get("type") != "file":
            raise GitHubError("Source is missing or unsupported")
        return decode_source(data)

    def tree(self, run) -> tuple[dict[str, str], bool]:
        repo = self._repository(run)
        head = run["head_sha"]
        commit = self._get(f"{repo}/git/commits/{head}")
        try:
            tree_sha = commit["tree"]["sha"]
            if commit["sha"] != head or not SHA_PATTERN.fullmatch(tree_sha):
                raise ValueError
        except (KeyError, TypeError, ValueError):
            raise GitHubError("GitHub did not return the expected commit tree") from None
        tree = self._get(f"{repo}/git/trees/{tree_sha}?recursive=1")
        if not isinstance(tree, dict) or not isinstance(tree.get("tree"), list) or tree.get("sha") != tree_sha:
            raise GitHubError("Invalid GitHub tree response")
        paths = {}
        # Ordinary blobs have these modes. Symlinks and submodules have their own Git modes.
        for entry in tree["tree"]:
            if (isinstance(entry, dict) and entry.get("mode") in {"100644", "100755"}
                    and entry.get("type") == "blob" and type(entry.get("size")) is int and 0 <= entry["size"] <= 100_000
                    and isinstance(entry.get("path"), str) and SHA_PATTERN.fullmatch(str(entry.get("sha")))):
                paths[entry["path"]] = entry["sha"]
        return paths, tree.get("truncated") is not False

    def blob(self, run, sha: str) -> str:
        if not SHA_PATTERN.fullmatch(sha):
            raise GitHubError("Invalid GitHub blob ID")
        data = self._get(f"{self._repository(run)}/git/blobs/{sha}")
        if not isinstance(data, dict) or data.get("sha") != sha:
            raise GitHubError("GitHub did not return the expected blob")
        return decode_source(data)

    def submit_review(self, run, payload: dict) -> int:
        response = self._call("POST", f"{self._repository(run)}/pulls/{run['number']}/reviews", self._token, payload)
        if not isinstance(response, dict) or type(response.get("id")) is not int or response["id"] <= 0:
            raise GitHubError("GitHub review response did not contain an ID", retryable=True)
        return response["id"]

    def find_review(self, run, marker: str) -> int | None:
        login = os.environ["GITHUB_APP_BOT_LOGIN"].lower()
        for page in range(1, 11):
            reviews = self._get(f"{self._repository(run)}/pulls/{run['number']}/reviews?per_page=100&page={page}")
            if not isinstance(reviews, list) or any(not isinstance(review, dict) for review in reviews):
                raise GitHubError("Invalid GitHub review list", retryable=True)
            for review in reviews:
                user = review.get("user") or {}
                body = review.get("body") or ""
                if (type(review.get("id")) is int and isinstance(user, dict) and user.get("type") == "Bot"
                        and str(user.get("login", "")).lower() == login and isinstance(body, str) and marker in body
                        and review.get("commit_id") == run["head_sha"]):
                    return review["id"]
            if len(reviews) < 100:
                break
        return None
