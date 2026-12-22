import os

MAX_ATTEMPTS = 3


def pgvector_enabled() -> bool:
    return os.getenv("REVIEW_PGVECTOR_ENABLED", "false").casefold() == "true"


def allowed_repository(installation: int, repository: int) -> bool:
    allowed = os.environ.get("GITHUB_ALLOWED_REPOSITORIES", "").split(",")
    return f"{installation}:{repository}" in {entry.strip() for entry in allowed}
