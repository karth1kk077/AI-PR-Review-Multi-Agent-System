import re

CREDENTIAL_TEXT = re.compile(r"gh[pousr]_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{20,}|sk-(?:proj-)?[A-Za-z0-9_-]{20,}"
                             r"|AKIA[A-Z0-9]{16}|password\s*[:=]|secret\s*[:=]|PRIVATE KEY", re.IGNORECASE)
