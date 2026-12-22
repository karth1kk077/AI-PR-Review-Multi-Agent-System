from backend.app.config import MAX_ATTEMPTS
from backend.app.database.review_store import record_publication, reserve_publication
from backend.app.github.client import GitHubError
from backend.app.models.review import Preview


def publication_marker(run_id: str) -> str:
    return f"<!-- multi-agent-pr-review:{run_id} -->"


def publish(run, client, preview: Preview) -> tuple[str, str]:
    serialized = preview.model_dump_json()
    # Persist intent before the POST. A network error can occur after GitHub accepts the review.
    if not reserve_publication(run, serialized):
        return "lease_lost", serialized
    comments = [
        {"path": finding.path, "line": finding.line, "side": finding.side,
         "body": f"**{finding.title}**\n\n{finding.evidence}\n\n{finding.suggestion}"}
        for finding in preview.findings[:preview.max_comments]
    ]
    body = (
        f"Advisory Python review for `{preview.revision}`. "
        f"Checked {preview.files_analyzed} changed files with policy version {preview.policy_version}. "
        f"Completed checks: {', '.join(agent for agent, result in preview.agents.items() if result == 'completed')}. "
        f"Found {len(preview.findings)} issues, "
        f"with {len(comments)} shown inline.\n\n{publication_marker(run['id'])}"
    )
    try:
        review_id = client.submit_review(run, {"commit_id": preview.revision, "event": "COMMENT",
                                              "body": body, "comments": comments})
    except GitHubError:
        return ("queued" if run["attempt"] < MAX_ATTEMPTS else "publication_unknown"), serialized
    record_publication(run["id"], review_id)
    return "published", serialized


def reconcile(run, client, pending) -> tuple[str, str]:
    """Recover a confirmed remote review using reads only, including after a worker restart."""
    review_id = pending["github_review_id"]
    if review_id is None:
        try:
            review_id = client.find_review(run, publication_marker(run["id"]))
        except GitHubError:
            review_id = None
    if review_id is not None:
        record_publication(run["id"], review_id)
        return "published", pending["preview"]
    return ("queued" if run["attempt"] < MAX_ATTEMPTS else "publication_unknown"), pending["preview"]
