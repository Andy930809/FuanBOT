---
name: codex-terminal-collab
description: Reliable Codex CLI collaboration workflow with evidence-first execution and status reporting.
always: false
requires:
  bins:
    - codex
---

# Codex Terminal Collaboration

Use this skill when tasks require calling Codex CLI from bot runtime.

## Goals

1. Keep the user informed during execution.
2. Persist complete command output for replay.
3. Enforce approval for destructive commands.

## Workflow

1. Precheck
- Verify `codex` exists (`codex --version`).
- Verify current directory state (`git status`).
- If repository trust checks block execution, report the exact blocker and apply the agreed fallback.

2. Execute
- Run `codex e '<task>'` through `exec`.
- Send status updates while waiting for long-running commands.

3. Evidence-first result
- Always provide:
  - command
  - exit_code
  - output_file
- Keep chat messages concise; store full stdout/stderr in `output_file`.

4. Failure handling
- Environment missing: explain what is missing and provide concrete fix commands.
- Timeout: state timeout, keep output log path, suggest retry strategy.
- Permission denied: request explicit approval and reuse the same command.

## Guardrails

1. Do not claim completion without command evidence.
2. Do not run destructive commands without user approval.
3. Prefer reproducible command sequences over implicit assumptions.
