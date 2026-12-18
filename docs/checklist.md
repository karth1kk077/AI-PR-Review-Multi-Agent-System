# Multi-Agent PR Review System Checklist

Follow the milestones in order and check off each task after you verify it. The [project brief](Multi-Agent-PR-Review-System.md) describes the full design. The [implementation trail](trail.md) has the current verification evidence and release gaps.

Milestone 5 is the MVP. Milestones 6–10 take it through the full project.

## 1. Set up the project and build a local webhook route

- [x] Create the project folders and starter files from Section 16 of the brief.
- [x] Define a FastAPI app and confirm it imports from the project root using the virtual environment.
- [x] Initialize Git and add ignore rules for virtual environments, local environment files, credentials, and generated files.
- [x] Record the Python version, dependency installation steps, and development server command in the README.
- [x] Define `POST /webhooks/github` on the existing router and register the router in the app.
- [x] Start the server and confirm the existing `GET /` route responds.
- [ ] Send synthetic PR data through `/docs` and confirm the endpoint returns the repository, PR number, and head SHA you sent.
- [x] Add a test for the local POST request and confirm the root route still works.

## 2. Authenticate GitHub events and retrieve PR diffs

- [x] Validate the GitHub webhook signature against the raw request body before parsing the payload.
- [x] Filter event types and handle the PR actions `opened`, `synchronize`, `reopened`, and `ready_for_review`.
- [x] Extract the delivery ID, installation ID, repository ID, PR number, and base and head SHAs.
- [x] Test valid, missing, and invalid signatures, malformed payloads, and unrelated events.
- [ ] Create a GitHub App, configure its webhook, and install it on one test repository. Grant the permissions needed for the operations under test.
- [ ] Authenticate API requests as the installation and keep keys, tokens, and the webhook secret out of the repository and logs.
- [x] Fetch PR metadata and paginated changed files. Record when a patch is missing or the diff is incomplete. Verified with GitHub API fixtures.
- [x] Parse diff hunks into file paths and old and new line numbers. Cover added, deleted, renamed, and binary files.
- [ ] Open a PR in the test repository, retrieve its changes, and confirm that pushing a new commit produces a request for the new head SHA.

## 3. Build the single-reviewer baseline and publish one review

- [ ] Define Pydantic models for review requests, agent outputs, and findings. Include path, line range, category, severity, confidence, evidence, and a suggested fix.
- [ ] Prepare small Python PR fixtures with known issues and at least one clean PR.
- [ ] Pass a bounded diff to one LLM reviewer and validate its structured response. Use recorded or fake responses for repeatable tests.
- [x] Check that a finding's path, line range, and diff side support an inline comment.
- [x] Generate a summary and a preview of the comments locally before enabling publication.
- [ ] Publish one GitHub review with its summary and verified inline comments on the test repository.
- [ ] Confirm that the comment lands on the intended changed line and that the clean PR produces zero inline findings.
- [ ] Save the fixtures and expected findings for later comparison with the multi-agent system.

## 4. Persist review jobs and handle new commits

- [ ] Add PostgreSQL migrations for installations, repositories, pull requests, webhook events, review runs, agent runs, findings, and published comments.
- [ ] Persist accepted events and dispatch review work to a Celery worker through Redis. Return the webhook response promptly.
- [x] Deduplicate deliveries by delivery ID and review jobs by repository, PR, and reviewed revision. Test repeated and concurrent deliveries.
- [ ] Track queued, running, completed, failed, and superseded runs. Record enough detail to retry transient failures safely.
- [x] Verify that the diff matches the requested revision and recheck the current PR head before publication. Verified with GitHub API fixtures.
- [ ] Persist GitHub review identifiers and reconcile an uncertain publishing result before retrying to avoid duplicate comments.
- [ ] Handle installation and repository-access changes. Surface job progress and outcomes through GitHub Checks.
- [x] Test a worker retry, a duplicate delivery, and a push during an active review. Verify that output from a superseded run is withheld. Verified with GitHub API fixtures.

## 5. Build the multi-agent MVP

- [ ] Give the bug, code quality, and security agents distinct responsibilities, evidence sources, and structured outputs. Keep security findings focused on code evidence and remediation.
- [ ] Build the LangGraph workflow to prepare context, choose agents based on the changed files, run them in parallel, verify findings, aggregate results, and publish.
- [ ] Set time and usage limits. Define how the workflow handles a timed-out agent, a failed agent, or an invalid response.
- [ ] Verify that each finding is supported by the reviewed code, is introduced or affected by the PR, and has a technically sound suggestion.
- [ ] Give uncertain findings a bounded follow-up for more evidence. Exclude findings that remain unsupported.
- [ ] Deduplicate findings about the same issue, prioritize the verified findings, and produce one review and summary per run.
- [ ] Demonstrate the MVP with a real test PR. Confirm that a new push triggers an updated review, a duplicate delivery yields no duplicate review, and a partial agent failure has a visible outcome.

## 6. Add repository intelligence and hybrid retrieval

- [ ] Build a context builder that reads the authorized repository at the correct revision and filters generated, irrelevant, and oversized files.
- [ ] Parse Python and TypeScript with Tree-sitter. Index functions, classes, imports, dependencies, and relevant test files.
- [ ] Chunk code at symbol boundaries and store file paths, line ranges, and revision metadata.
- [ ] Add PostgreSQL migrations for code chunks and embeddings, with pgvector for vector retrieval.
- [ ] Combine diff context, keywords, symbols, dependencies, test mapping, and semantic search to retrieve bounded context for each agent.
- [ ] Refresh the relevant index entries after changes and keep retrieval scoped to the authorized repository and revision.
- [ ] Test a PR whose correct review depends on finding an unchanged caller, validator, or test elsewhere in the repository.

## 7. Add deterministic analysis and the remaining reviewers

- [ ] Integrate static analysis for the supported languages and normalize diagnostics into evidence records with a source, path, and location.
- [ ] Cover security patterns, exposed secrets, vulnerable dependencies, lint and type checks, and complexity with tools suited to each purpose. Use Section 8 of the brief to select the tools.
- [ ] Add the performance, testing, and architecture reviewers and route them to relevant changes and evidence.
- [ ] Feed static diagnostics and repository context into verification. Check whether a diagnostic is relevant to the PR before treating it as a finding.
- [ ] If the system executes PR code or tests, use an isolated worker with resource limits, restricted network access, and no production credentials.
- [ ] Verify the new reviewers on fixtures with a performance issue, missing coverage, and an architecture violation.

## 8. Add repository memory, feedback, and the dashboard

- [ ] Persist users, organizations, repository rules, developer feedback, and per-run token usage and cost estimates.
- [ ] Keep current run state available to the workflow. Retrieve relevant repository rules and previous feedback explicitly for later reviews.
- [ ] Build GitHub sign-in and authorize access to each organization and repository in the backend.
- [ ] Build the Next.js views for the dashboard, repositories, PRs, changed files and findings, and review history.
- [ ] Show agent run status, tools used, and verification outcomes in the agent activity view.
- [ ] Add repository settings, agent controls, and a way to accept or dismiss findings.
- [ ] Show security findings, review quality and latency metrics, and token usage and cost.
- [ ] Verify that a user can follow a review from queued to published, leave feedback, and access only their authorized repositories.

## 9. Evaluate quality and harden the system

- [ ] Build a labeled benchmark with clean PRs, known issues, ambiguous findings, and both supported languages. Record expected issue locations and acceptable fixes.
- [ ] Compare the single reviewer, multi-agent reviewer, and multi-agent reviewer with retrieval and verification on the same benchmark.
- [ ] Measure precision, recall, duplicate rate, inline line accuracy, fix correctness, latency, tokens, and cost per PR.
- [ ] Define the negative cases before reporting a false-positive rate. Track comment acceptance once real developer feedback is available.
- [ ] Review missed issues, incorrect findings, and cost outliers. Record the results and rerun the benchmark after changes.
- [ ] Test prompt injection through source, comments, and PR descriptions. Keep agent tools and publication controlled by the workflow.
- [ ] Test webhook replay handling and cross-organization access boundaries across the API, database, worker, dashboard, and retrieval.
- [ ] Verify that secrets and sensitive code are excluded from logs and traces, and that oversized PRs and provider failures respect the configured limits.
- [ ] Add OpenTelemetry and Langfuse instrumentation for run duration, agent errors, publishing outcomes, and model usage.

## 10. Deploy, document, and demonstrate

- [ ] Document local setup with Docker Compose, required environment variables, database migrations, and the GitHub App configuration.
- [ ] Configure GitHub Actions to run backend tests, frontend checks, and representative end-to-end tests.
- [ ] Deploy the API, worker, dashboard, PostgreSQL with pgvector, and Redis. Configure secrets, health checks, and monitoring.
- [ ] Document how to diagnose a missed delivery, failed worker job, failed publication, or migration issue.
- [ ] Run the full flow on the deployed system from PR open to inline review, then push a fix and verify the updated review and history.
- [ ] Publish the architecture overview, a demo walkthrough, benchmark results, and any known limitations in the project documentation.
