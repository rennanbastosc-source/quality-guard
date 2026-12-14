---
title: O Kody revisa cada push; o gate fixa o formato do diff
author: Rennanbastosc-source
date: 2026-12-14
branch: chore/kody-automatico
id: l-e66144d0
scope: repo
status: active
replaces: l-ebdeef2e
src: agent
touches:
  - kodus-config.yml
  - README.md
  - skills/create-pr/SKILL.md
  - skills/merge-pr/SKILL.md
  - skills/merge-pr/evals/rodada-correcao-threads-kody/case.yaml
  - skills/merge-pr/evals/rodada-correcao-threads-kody/graders/02-g.md
  - skills/merge-pr/scripts/kody_progress.py
  - skills/merge-pr/scripts/pr_facts.py
  - templates/kody/kodus-config.yml
  - tests/python/test_kody_progress.py
  - vault/40-Projects/quality-guard/modulos/Skill merge-pr.md
  - vault/40-Projects/quality-guard/modulos/Monitor do Kody.md
  - vault/40-Projects/quality-guard/modulos/Templates Python Go Ruby Kody e pre-push.md
---

## Decided
The owner chose automatic Kody review on every PR push because they prefer every pushed version to receive review and accepted the BYOK cost per call. Keep `automatedReviewActive: true`, `reviewCadence.type: automatic`, and `summary.generatePRSummary: false` in the same `kodus-config.yml` at each repo root because one shared config prevents repos from drifting; the file overrides the panel only when `kodusConfigFileOverridesWebPreferences` is enabled. The merge skill waits for the head's Kody check or monitors the run because it should not request a duplicate review. Use `@kody start-review` only when automation does not start or is skipped. Group thread fixes into one push because each push starts another paid review. A green check still requires inspecting open threads because it only confirms the run completed. Never use `@kody review --force` without authorization because it reviews the whole PR again.

The diff-coverage gate passes `--src-prefix=a/ --dst-prefix=b/ --no-color --no-ext-diff --no-textconv` to `git diff` because the parser recognizes only `+++ b/`; local Git settings can otherwise change the format, hide added lines, and approve without checking coverage.

## Tried and ruled out
- Request-only review was replaced because the owner preferred automatic review on every PR and accepted the per-call cost.
- Treating repeated diff-coverage failures as flaky tests was rejected because all failures had the same cause: Git settings changed the diff format.
- Setting `GIT_CONFIG_GLOBAL=/dev/null` in tests was rejected because it hides the environment that caused the false green instead of keeping the parser correct.
- Using local `kodus review` as PR review was rejected because findings stay in the terminal and do not become review threads for merge-pr to inspect.

## Watch out
- Enable `kodusConfigFileOverridesWebPreferences: true` because otherwise Kodus may ignore the root file and use the panel value.
- `needs_request: true` right after a push is not enough to comment because automation may still be starting; wait or confirm it did not start. A skipped check can use the manual fallback.
- `kodus hook install` writes to `.git/hooks/pre-push` and ignores `core.hooksPath`, so it does not replace PR review.
- Test the diff parser with settings that change prefixes, color, external diff and textconv because suppressing global Git config would hide the false green.

In the code: `templates/kody/kodus-config.yml`, `kodus-config.yml`, `README.md`, `skills/merge-pr/SKILL.md`, `skills/merge-pr/scripts/pr_facts.py`, `skills/merge-pr/scripts/kody_progress.py`, `tests/python/test_kody_progress.py`, `templates/js-ts/scripts/check-diff-coverage.mjs`, and `tests/check-diff-coverage.test.mjs`. The current Kody state comes from the PR check and `kody_progress.py`; identical repo config still depends on the remote panel override.
