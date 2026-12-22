import re
from dataclasses import dataclass

HUNK = re.compile(r"@@ -(\d{1,9})(?:,(\d{1,9}))? \+(\d{1,9})(?:,(\d{1,9}))? @@.*")


def validate_path(path: str) -> str:
    if (not isinstance(path, str) or len(path) > 1024 or "\\" in path
            or any(part in {"", ".", ".."} for part in path.split("/"))
            or any(ord(char) < 32 or ord(char) == 127 for char in path)):
        raise ValueError("Unsupported repository path")
    return path


@dataclass(frozen=True)
class ChangedFile:
    path: str
    previous_path: str | None
    status: str
    added: dict[int, str]
    removed: dict[int, str]
    limitation: str | None = None


def parse_hunks(patch: str) -> tuple[dict[int, str], dict[int, str]]:
    """Map the old and new sides independently so only real changed lines become anchors."""
    added, removed = {}, {}
    old = new = 0
    old_remaining = new_remaining = 0
    in_hunk = False
    for line in patch.removesuffix("\n").split("\n"):
        match = HUNK.fullmatch(line)
        if match:
            old_start, old_count, new_start, new_count = match.groups()
            old_start, new_start = int(old_start), int(new_start)
            if (old_remaining or new_remaining or old_start + (old_count == "0") < old
                    or new_start + (new_count == "0") < new):
                raise ValueError("Overlapping or incomplete diff hunk")
            old, new = old_start, new_start
            old_remaining, new_remaining = int(old_count or "1"), int(new_count or "1")
            if (old == 0 and old_remaining) or (new == 0 and new_remaining):
                raise ValueError("Invalid diff line number")
            in_hunk = True
            continue
        if not in_hunk:
            raise ValueError("Diff hunk header missing")
        if line == r"\ No newline at end of file":
            continue
        prefix, content = line[:1], line[1:]
        if prefix not in {"+", "-", " "}:
            raise ValueError("Unknown diff line kind")
        if prefix == "+":
            added[new] = content
        if prefix == "-":
            removed[old] = content
        # Context advances both counters. An addition or deletion advances just its own side.
        if prefix != "+":
            old += 1
            old_remaining -= 1
        if prefix != "-":
            new += 1
            new_remaining -= 1
        if old_remaining < 0 or new_remaining < 0:
            raise ValueError("Diff hunk count exceeded")
    if old_remaining or new_remaining:
        raise ValueError("Truncated diff hunk")
    return added, removed


def changed_file(metadata: dict) -> ChangedFile:
    path = validate_path(metadata.get("filename"))
    previous_path = metadata.get("previous_filename")
    if previous_path is not None:
        validate_path(previous_path)
    status = metadata.get("status", "unknown")
    patch = metadata.get("patch")
    if not isinstance(patch, str) or not patch:
        return ChangedFile(path, previous_path, status, {}, {}, "Patch unavailable")
    if len(patch) > 200_000:
        return ChangedFile(path, previous_path, status, {}, {}, "Patch exceeds size limit")
    try:
        added, removed = parse_hunks(patch)
        if (len(added), len(removed)) != (metadata.get("additions"), metadata.get("deletions")):
            raise ValueError("Patch counts do not match changed-file metadata")
    except ValueError:
        return ChangedFile(path, previous_path, status, {}, {}, "Incomplete or invalid patch")
    return ChangedFile(path, previous_path, status, added, removed)
