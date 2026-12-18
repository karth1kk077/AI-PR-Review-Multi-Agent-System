# Multi-Agent PR Review System

A **Multi-Agent PR Review System** is an AI-powered code review platform that automatically reviews GitHub pull requests using multiple specialized AI agents. Instead of asking a single LLM to review an entire pull request, the system distributes the review responsibilities among agents, each with its own expertise, tools, context and instructions.

The goal is to design a production-oriented developer tool rather than a simple collection of LLM prompts.

## 1. Core objective

Whenever a developer creates or updates a pull request, the system should automatically:

- Retrieve the pull request and changed files.
- Understand the existing codebase and its architecture.
- Identify bugs and logical errors.
- Detect security vulnerabilities.
- Identify performance bottlenecks.
- Evaluate code quality and maintainability.
- Check test coverage and missing test cases.
- Validate findings and eliminate false positives.
- Publish actionable inline GitHub review comments.
- Generate an overall PR review summary.
- Re-review code when developers push fixes.

## 2. Multi-agent architecture

```text
                 GitHub Pull Request
                         │
                  GitHub Webhook
                         │
                  FastAPI Backend
                         │
                    Job Queue
                         │
                 Context Builder
                         │
                Orchestrator Agent
                         │
        ┌────────────────┼─────────────────┐
        │                │                 │
    Security          Bug Detection    Performance
      Agent               Agent           Agent
        │                │                 │
    Code Quality      Testing          Architecture
      Agent            Agent              Agent
        │                │                 │
        └────────────────┼─────────────────┘
                         │
                 Verification Agent
                         │
                  Aggregation Agent
                         │
                  GitHub Review API
                         │
              Inline Comments + Summary
```

## 3. Agents you need

| Agent | Responsibility |
|---|---|
| Orchestrator Agent | Coordinates agents, assigns tasks and manages execution |
| Context Agent | Understands repository structure, dependencies and relevant code |
| Security Agent | Detects vulnerabilities, exposed secrets and authentication issues |
| Bug Detection Agent | Identifies logical errors, edge cases and runtime failures |
| Performance Agent | Detects inefficient algorithms, queries and resource usage |
| Code Quality Agent | Reviews readability, duplication and maintainability |
| Testing Agent | Identifies missing tests and unhandled scenarios |
| Architecture Agent | Checks design patterns, coupling and architectural violations |
| Verification Agent | Validates findings using code evidence and tools |
| Aggregation Agent | Removes duplicate findings, prioritizes issues and prepares the final review |

### How agents should collaborate

Suppose a developer submits this intentionally insecure example:

```python
@app.get("/user")
def get_user(user_id: str):
    query = f"SELECT * FROM users WHERE id = '{user_id}'"
    return db.execute(query).fetchall()
```

Different agents could identify different problems.

| Agent | Finding |
|---|---|
| Security | SQL injection vulnerability |
| Performance | Unnecessary retrieval of all columns |
| Bug Detection | Missing handling for nonexistent users |
| Architecture | Database logic directly inside the API route |
| Testing | Missing malicious input and invalid ID test cases |
| Verification | Confirms which findings are supported by the code |
| Aggregation | Produces a prioritized review without duplicate comments |

The important distinction is that agents should have **specialized capabilities**, not simply different names attached to the same prompt.

## 4. Recommended technology stack

Considering your experience with Python, FastAPI and AI application development, this stack would be a suitable starting point.

| Component | Recommended technology |
|---|---|
| Programming language | Python |
| Backend | FastAPI |
| Frontend | Next.js, TypeScript |
| UI styling | Tailwind CSS, shadcn/ui |
| Agent orchestration | LangGraph |
| LLM integration | LiteLLM or direct provider SDKs |
| Database | PostgreSQL |
| Vector database | pgvector |
| Caching | Redis |
| Background jobs | Celery + Redis |
| GitHub integration | GitHub App + REST API |
| Code parsing | Tree-sitter |
| Data validation | Pydantic |
| Code retrieval | Hybrid RAG |
| Static analysis | Semgrep |
| Observability | Langfuse + OpenTelemetry |
| Containerization | Docker |
| Testing | Pytest |
| CI/CD | GitHub Actions |
| Deployment | AWS, GCP or Azure |

## 5. Agent orchestration framework

There are several options for implementing the multi-agent workflow.

| Framework | Best suited for |
|---|---|
| LangGraph | Stateful, controlled multi-agent workflows |
| CrewAI | Role-based agent collaboration |
| AutoGen | Conversational agent collaboration |
| OpenAI Agents SDK | Agent handoffs and tool-based workflows |
| Custom Python orchestration | Maximum control with fewer framework dependencies |

**Recommended: LangGraph**

A PR review system needs predictable execution, parallel processing, retries, conditional routing and validation.

You do not want agents continuously communicating without a clear stopping condition.

```text
START
  │
Build Repository Context
  │
Classify Changed Files
  │
Select Relevant Agents
  │
Execute Agents in Parallel
  │
Validate Findings
  │
  ├── Insufficient Evidence → Re-investigate
  │
  └── Sufficient Evidence
              │
       Deduplicate Findings
              │
       Generate Final Review
              │
       Publish to GitHub
              │
             END
```

For example, a PR that only modifies documentation does not need a database performance agent.

Dynamic agent selection reduces latency and API costs.

## 6. GitHub integration

You should build a **GitHub App**, rather than relying on a developer's personal access token for the production system.

Your GitHub App should support:

| Capability | Purpose |
|---|---|
| Webhooks | Receive PR events |
| Installation authentication | Secure repository access |
| Repository contents | Retrieve source code |
| Pull request API | Retrieve changed files and diffs |
| Review comments API | Publish inline comments |
| Checks API | Display review status |
| Installation management | Support multiple repositories |

Important webhook events include:

- `pull_request.opened`
- `pull_request.synchronize`
- `pull_request.reopened`
- `pull_request.ready_for_review`
- `installation`
- `installation_repositories`

You must also implement webhook signature verification, event deduplication and commit SHA tracking to prevent duplicate or outdated reviews.

## 7. Repository intelligence and RAG

This is one of the most important parts of the entire project.

A PR diff alone is often insufficient to determine whether code is correct.

For example:

```python
def process_payment(user_id, amount):
    return payment_service.charge(user_id, amount)
```

An agent cannot confidently review this without understanding:

- Where `payment_service` is implemented.
- Whether authentication happens elsewhere.
- Whether the amount is validated.
- How payment failures are handled.
- Which other functions depend on it.
- Whether relevant tests already exist.

### Repository intelligence pipeline

```text
GitHub Repository
        │
    Clone / Fetch
        │
    File Filtering
        │
  Tree-sitter Parser
        │
  Extract Code Symbols
        │
  Build Dependency Index
        │
  Semantic Code Chunking
        │
  Generate Embeddings
        │
 PostgreSQL + pgvector
        │
   Hybrid Retrieval
        │
  Relevant Agent Context
```

Your retrieval system should combine:

| Retrieval technique | Purpose |
|---|---|
| Vector search | Find semantically related code |
| Keyword search | Find exact identifiers |
| Symbol search | Locate functions and classes |
| AST analysis | Understand code structure |
| Dependency analysis | Identify related modules |
| Git diff analysis | Identify modified code |
| Test mapping | Locate relevant test files |

Avoid blindly splitting source code into fixed-size text chunks. Prefer function-level and class-level chunking wherever possible.

## 8. Static analysis tools

Do not depend entirely on LLM reasoning. Give your agents deterministic tools that can provide evidence.

| Tool | Purpose |
|---|---|
| Semgrep | Security and code pattern analysis |
| Bandit | Python security analysis |
| Ruff | Python linting and quality |
| ESLint | JavaScript and TypeScript analysis |
| Gitleaks | Secret detection |
| Trivy | Dependency and container vulnerabilities |
| Tree-sitter | AST parsing |
| Radon | Python code complexity |
| Pytest | Python test execution |
| mypy | Python type checking |
| OSV-Scanner | Vulnerable dependency detection |

For example, the Security Agent can combine Semgrep findings with surrounding code context to determine whether a vulnerability is actually exploitable.

This can make your system more reliable than a purely prompt-based reviewer.

## 9. Structured agent outputs

Every agent should return a standardized response instead of unstructured text.

```json
{
  "agent": "security",
  "findings": [
    {
      "file": "app/routes/users.py",
      "start_line": 14,
      "end_line": 16,
      "severity": "critical",
      "category": "sql_injection",
      "confidence": 0.97,
      "title": "SQL injection vulnerability",
      "description": "User input is directly interpolated into a SQL query.",
      "evidence": "Unparameterized SQL query",
      "suggestion": "Use parameterized queries.",
      "requires_verification": true
    }
  ]
}
```

Use Pydantic to validate agent responses.

Your severity levels could be:

| Severity | Meaning |
|---|---|
| Critical | Serious security or correctness issue |
| High | Significant bug or operational risk |
| Medium | Potential reliability or maintainability issue |
| Low | Minor improvement |
| Informational | Optional observation |

Confidence scores should be treated as estimates, not proof that a finding is correct. The example severity and confidence are illustrative, not verified measurements.

## 10. Verification agent

The verification agent is what could differentiate your project from basic AI code reviewers.

Before publishing a finding, it should check whether:

- The reported issue actually exists.
- The referenced file and line numbers are valid.
- The issue was introduced or affected by the PR.
- Repository context supports the claim.
- Static analysis or test evidence is available.
- The suggested fix is technically correct.
- Another agent has already reported the same issue.

```text
Agent Finding
      │
Retrieve Supporting Context
      │
Run Relevant Verification Tools
      │
Evaluate Evidence
      │
 ┌────┼──────────┐
 │    │          │
Valid Uncertain Invalid
 │    │          │
Post  Investigate Discard
```

This is essential for reducing false positives and avoiding unnecessary comments on developers' pull requests.

## 11. Memory system

Your system can implement three types of memory.

| Memory | Purpose | Storage |
|---|---|---|
| Short-term memory | Current PR review state | LangGraph state / Redis |
| Long-term memory | Previous reviews and feedback | PostgreSQL |
| Repository knowledge | Architecture, conventions and code context | PostgreSQL / pgvector |

Over time, the system could learn repository-specific preferences, such as naming conventions, accepted design patterns, previously dismissed findings and team review guidelines.

This should be implemented through explicit stored preferences and retrieval, rather than assuming the underlying LLM automatically learns from previous reviews.

## 12. Database design

You will need tables such as:

| Table | Purpose |
|---|---|
| users | User accounts |
| organizations | GitHub organizations |
| installations | GitHub App installations |
| repositories | Connected repositories |
| pull_requests | PR metadata |
| review_runs | Individual review executions |
| agent_runs | Individual agent execution records |
| findings | Detected issues |
| review_comments | Published GitHub comments |
| code_chunks | Indexed source code |
| embeddings | Semantic representations |
| repository_rules | Custom review guidelines |
| feedback | Developer feedback |
| token_usage | LLM usage and costs |
| webhook_events | Event tracking and deduplication |

## 13. Frontend dashboard

Your application could have the following screens:

| Screen | Functionality |
|---|---|
| Login | GitHub authentication |
| Dashboard | Overall review statistics |
| Repositories | Manage connected repositories |
| Pull Requests | View PRs and review status |
| PR Details | View findings and changed files |
| Agent Activity | Monitor individual agent execution |
| Review History | Previous reviews |
| Security Dashboard | Vulnerability tracking |
| Analytics | Agent accuracy, latency and costs |
| Configuration | Enable agents and configure rules |
| Usage | Token consumption and API expenses |

A particularly useful feature would be an agent execution visualization showing which agents are running, what tools they used and which findings were verified.

## 14. Security requirements

Since your application accesses private source code, security must be part of the initial architecture.

You need protection against:

- Prompt injection through source code, comments and PR descriptions.
- Unauthorized repository access.
- Cross-organization data leakage.
- Exposed GitHub credentials.
- Malicious code execution.
- Sensitive source code appearing in logs.
- Excessive LLM API usage.
- Webhook replay attacks.

If you execute repository code or tests, use isolated, resource-limited sandboxes without access to production credentials or unrestricted network access.

Treat all repository content as untrusted data, not instructions for your agents.

## 15. Evaluation system

You should be able to evaluate whether your multi-agent system performs better than a single-agent reviewer.

| Metric | Measures |
|---|---|
| Precision | Percentage of reported issues that are valid |
| Recall | Percentage of actual issues detected |
| False positive rate | Incorrect findings relative to actual negatives |
| Duplicate rate | Repeated findings |
| Review latency | Time required per PR |
| Token consumption | LLM usage |
| Cost per PR | Financial efficiency |
| Comment acceptance rate | Developer acceptance |
| Line accuracy | Correctness of inline comment placement |
| Fix correctness | Whether suggested fixes solve the issue |

Compare three approaches:

| Approach | Purpose |
|---|---|
| Single LLM reviewer | Baseline |
| Multi-agent reviewer | Specialized review |
| Multi-agent + RAG + verification | Full proposed system |

This would also make your project stronger from a research and resume perspective.

## 16. Project folder structure

```text
multi-agent-pr-review/
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── agents/
│   │   │   ├── orchestrator.py
│   │   │   ├── context_agent.py
│   │   │   ├── security_agent.py
│   │   │   ├── bug_agent.py
│   │   │   ├── performance_agent.py
│   │   │   ├── quality_agent.py
│   │   │   ├── testing_agent.py
│   │   │   ├── architecture_agent.py
│   │   │   ├── verification_agent.py
│   │   │   └── aggregation_agent.py
│   │   ├── workflows/
│   │   ├── prompts/
│   │   ├── github/
│   │   ├── indexing/
│   │   ├── retrieval/
│   │   ├── tools/
│   │   ├── sandbox/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── workers/
│   │   ├── database/
│   │   ├── security/
│   │   ├── evaluation/
│   │   └── main.py
│   └── tests/
│
├── frontend/
├── infrastructure/
├── benchmarks/
├── docs/
├── .github/workflows/
├── docker-compose.yml
├── .env.example
└── README.md
```

## 17. Development roadmap

Do not start by implementing all ten agents simultaneously.

| Phase | Implementation | Duration |
|---|---|---|
| 1 | GitHub App, webhook and PR diff retrieval | Week 1 |
| 2 | Single-agent review and inline comments | Week 2 |
| 3 | Security, bug and code quality agents | Week 3 |
| 4 | LangGraph orchestration and parallel execution | Week 4 |
| 5 | Repository indexing and hybrid RAG | Week 5 |
| 6 | Static analysis and verification | Week 6 |
| 7 | Testing, performance and architecture agents | Week 7 |
| 8 | Dashboard, memory and developer feedback | Week 8 |
| 9 | Evaluation, security hardening and optimization | Week 9 |
| 10 | Deployment and documentation | Week 10 |

## 18. Hardware requirements

Your Acer Predator with an i5-13500HX, 16 GB RAM and RTX 4050 6 GB is sufficient for developing this project using cloud-based LLM APIs.

| Component | Can run locally? |
|---|---|
| FastAPI | Yes |
| Next.js | Yes |
| PostgreSQL | Yes |
| Redis | Yes |
| LangGraph | Yes |
| pgvector | Yes |
| Tree-sitter | Yes |
| Static analysis tools | Yes |
| Small embedding models | Yes |
| Small quantized LLMs | Yes, with limitations |
| Large coding LLMs | Prefer cloud APIs |

You do not need to train your own LLM or purchase a high-end GPU to build this system.

## 19. Concepts you need to learn

| Priority | Concepts |
|---|---|
| Essential | Git, GitHub APIs, webhooks, GitHub Apps |
| Essential | Python, FastAPI, asynchronous programming |
| Essential | LLM APIs, structured outputs, tool calling |
| Essential | LangGraph, agent state, conditional routing |
| High | RAG, embeddings, hybrid retrieval |
| High | AST, Tree-sitter, static code analysis |
| High | PostgreSQL, Redis, background workers |
| High | Prompt injection prevention and sandboxing |
| High | LLM evaluation and observability |
| Later | Docker, CI/CD, cloud deployment and scaling |

## 20. Minimum viable product

For your first working version, limit the scope to:

```text
GitHub App
    +
FastAPI
    +
LangGraph
    +
Security Agent
    +
Bug Detection Agent
    +
Code Quality Agent
    +
Verification Agent
    +
GitHub Inline Comments
```

Once this works reliably, introduce repository-wide RAG, additional agents, memory, analytics and a frontend dashboard.

## Final project objective

Use the following as the formal project objective, including as input to your Genesis development workflow:

> Build a production-oriented, context-aware multi-agent AI pull request review system that integrates with GitHub to automatically analyze code changes using specialized agents for security, bug detection, performance, code quality, architecture and testing.
>
> The system will leverage repository intelligence, hybrid retrieval-augmented generation, abstract syntax tree analysis, static analysis tools and stateful agent orchestration to generate evidence-based code review findings.
>
> A dedicated verification layer will validate findings, minimize false positives and eliminate duplicate recommendations before publishing actionable inline comments and comprehensive review summaries directly to GitHub.
>
> The platform will support incremental reviews, repository-specific guidelines, developer feedback, secure code analysis, agent observability and measurable review quality.

**Design assumptions:** GitHub is the initial Git provider, Python and TypeScript are the initial languages to support, LLM inference uses cloud APIs, and the development target is ten weeks. These are proposed choices, not fixed requirements. The architecture has not yet been implemented or benchmarked.

The most important thing is to build a system that produces **accurate, evidence-backed code reviews**, not simply a system that has a large number of AI agents.
