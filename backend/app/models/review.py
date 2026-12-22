from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Severity = Literal["critical", "high", "medium", "low", "informational"]
AgentName = Literal["security", "bug", "quality", "performance", "testing", "architecture"]
ALL_AGENTS = ("security", "bug", "quality", "performance", "testing", "architecture")


class ArchitectureRule(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    source_prefix: str = Field(min_length=1, max_length=200, pattern=r"^[A-Za-z0-9_./-]+/$")
    module_prefix: str = Field(min_length=1, max_length=200, pattern=r"^(?:[A-Za-z_]\w*\.)*[A-Za-z_]\w*$")


class ReviewPolicy(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    version: int = Field(default=1, ge=1)
    enabled_agents: tuple[AgentName, ...] = Field(default=ALL_AGENTS, max_length=6)
    minimum_severity: Severity = "low"
    max_comments: int = Field(default=10, ge=0, le=10)
    forbidden_imports: tuple[ArchitectureRule, ...] = Field(default=(), max_length=40)
    static_tools: tuple[Literal["ruff", "bandit", "semgrep", "gitleaks", "eslint", "mypy",
                                "radon", "osv-scanner", "trivy", "pytest"], ...] = Field(default=(), max_length=10)


class Candidate(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")

    agent: AgentName
    path: str = Field(min_length=1, max_length=1024)
    line: int = Field(ge=1)
    rule: str = Field(min_length=1, max_length=80)
    severity: Severity
    title: str = Field(min_length=1, max_length=150)
    evidence: str = Field(min_length=1, max_length=500)
    suggestion: str = Field(min_length=1, max_length=500)


class VerifiedFinding(Candidate):
    revision: str = Field(pattern=r"^[0-9a-f]{40}$")
    side: Literal["RIGHT"] = "RIGHT"
    supported_by: list[str] = Field(default_factory=list)


class ToolEvidence(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True)

    path: str
    line: int | None = Field(ge=1)
    rule: str = Field(pattern=r"^[A-Za-z0-9_.-]{1,96}$")
    severity: Severity
    message: str


class ToolReport(BaseModel):
    tool: str
    version: str | None = None
    status: Literal["clean", "issues", "failed", "timeout", "disabled", "skipped", "unavailable"]
    duration_ms: int = 0
    exit_code: int | None = None
    cpu_ms: int | None = None
    rss_kb: int | None = None
    outside_diff: int = 0
    evidence: list[ToolEvidence] = Field(default_factory=list)


class ContextReference(BaseModel):
    path: str
    symbol: str
    start_line: int
    end_line: int


class BaselineCandidate(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    path: str = Field(min_length=1, max_length=1024)
    line: int = Field(ge=1)
    title: str = Field(min_length=1, max_length=150)
    description: str = Field(min_length=1, max_length=500)
    suggestion: str = Field(min_length=1, max_length=500)


class BaselineResult(BaseModel):
    model: str
    status: Literal["completed", "partial", "unavailable"]
    candidates: list[BaselineCandidate] = Field(default_factory=list, max_length=20)
    input_tokens: int = Field(default=0, ge=0)
    output_tokens: int = Field(default=0, ge=0)


class Preview(BaseModel):
    revision: str = Field(pattern=r"^[0-9a-f]{40}$")
    files_analyzed: int = Field(ge=0)
    agents: dict[AgentName, Literal["completed", "failed", "skipped"]]
    findings: list[VerifiedFinding]
    limitations: list[str]
    related_context: list[ContextReference] = Field(default_factory=list)
    policy_version: int = Field(default=1, ge=1)
    max_comments: int = Field(default=10, ge=0, le=10)
    model_baseline: BaselineResult | None = None
    scanner_image: str | None = None
    tools: list[ToolReport] = Field(default_factory=list)
