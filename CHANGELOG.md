# Changelog

## 0.2.0 — 2026-12-19

- Add course-workflow orchestration; all five existing skills remain individually usable.
- Add a declarative learning-cycle workflow and locked, atomically saved course-local state.
- Support feedback → review → remediation → learner answer → re-review → tutor → site → deploy, with explicit pauses and resumable stages.
- Preserve original submissions and reuse existing feedback evidence validation for remediation.
- Add isolated workflow integration tests; no real learner workflow is started by upgrading.

## 0.1.2 — 2026-12-15

- Fix `gh api` issue pagination by passing GET query fields as separate typed CLI arguments instead of embedding `&` parameters in the endpoint.
- Add a regression test for the exact `gh api` argument vector.


## 0.1.1 — 2026-12-15

- `course-feedback sync` now automatically downloads a single JSON attachment from a verified GitHub Issue and imports it without asking the learner to save or paste the file.
- Restricts attachment URLs to GitHub HTTPS attachment paths and GitHub asset redirect hosts, caps downloads at 2 MiB, strips credentials across host redirects, and checks the attachment submission ID against the Issue body.
- Adds tests for automatic attachment import, repeated sync, unsupported/multiple links, mismatched IDs, size limits, and redirect credential handling.
