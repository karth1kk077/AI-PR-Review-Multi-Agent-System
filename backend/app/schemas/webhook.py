from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

PositiveID = Annotated[int, Field(strict=True, gt=0, le=2**63 - 1)]
SHA = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{40}$")]
RepositoryName = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9-]+/[A-Za-z0-9_.-]+$", max_length=140)]


class Installation(BaseModel):
    id: PositiveID


class Repository(BaseModel):
    id: PositiveID
    full_name: RepositoryName


class Revision(BaseModel):
    sha: SHA


class PullRequest(BaseModel):
    state: str
    draft: Annotated[bool, Field(strict=True)]
    base: Revision
    head: Revision


class PullRequestEvent(BaseModel):
    installation: Installation
    repository: Repository
    number: PositiveID
    pull_request: PullRequest
