"""Shell execution tool with safety checks."""

from __future__ import annotations

import asyncio
import hashlib
import json
import locale
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, Optional

from .base import Tool


class ExecTool(Tool):
    name = "exec"
    description = "Run a shell command within the workspace"
    parameters: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "command": {"type": "string"},
            "working_dir": {"type": "string"},
            "timeout_seconds": {"type": "integer"},
        },
        "required": ["command"],
    }

    def __init__(
        self,
        workspace: Path,
        timeout_seconds: int = 60,
        restrict_to_workspace: bool = True,
        audit_enabled: bool = True,
        audit_path: Optional[Path] = None,
        playwright_command_policy: str = "warn",
        capture_full_output: bool = True,
        output_log_dir: Optional[Path | str] = None,
        result_max_chars: int | None = 4000,
        codex_evidence_required: bool = True,
        audit_sink: Optional[Callable[[dict[str, Any]], None]] = None,
    ) -> None:
        self._workspace = workspace.expanduser().resolve()
        self._timeout_seconds = timeout_seconds
        self._restrict_to_workspace = restrict_to_workspace
        self._audit_enabled = audit_enabled
        self._audit_path = audit_path or self._workspace / "logs" / "exec_audit.jsonl"
        raw_output_log_dir = (
            Path(output_log_dir).expanduser()
            if output_log_dir is not None
            else self._workspace / "logs" / "exec_output"
        )
        if not raw_output_log_dir.is_absolute():
            raw_output_log_dir = self._workspace / raw_output_log_dir
        self._output_log_dir = raw_output_log_dir.resolve()
        self._capture_full_output = bool(capture_full_output)
        self._result_max_chars = self._normalize_result_max_chars(result_max_chars)
        self._codex_evidence_required = bool(codex_evidence_required)
        self._audit_sink = audit_sink
        self._playwright_command_policy = self._normalize_playwright_policy(
            playwright_command_policy
        )
        self._context: Dict[str, Any] = {}
        self._session_key: str = ""
        self._deny_patterns = [
            r"\b(format|mkfs|diskpart)\b",
            r"\b(shutdown|reboot)\b",
            r":\(\)\s*\{.*\};\s*:",
        ]
        self._approval_patterns = [
            r"\brm\s+-[rf]{1,2}\b",
            r"\bgit\s+reset\s+--hard\b",
            r"\bgit\s+clean\s+-[^\n]*\bf\b",
            r"\bremove-item\b",
            r"\bdel\b",
            r"\berase\b",
        ]
        self._high_risk_patterns = [
            r"\b(curl|wget)\b[^\n]*\|\s*(sh|bash|zsh|powershell|pwsh)\b",
            r"\|\s*(sh|bash|zsh|powershell|pwsh)\b",
            r"\b(invoke-expression|iex)\b",
            r"\bset-executionpolicy\b",
        ]

    def set_context(self, context: Dict[str, Any]) -> None:
        self._context = context

    def set_session_key(self, session_key: Optional[str]) -> None:
        self._session_key = session_key or ""

    async def execute(
        self,
        command: str,
        working_dir: Optional[str] = None,
        timeout_seconds: Optional[int] = None,
    ) -> str:
        start = datetime.now(timezone.utc)
        status = "ok"
        error_message = ""
        exit_code: Optional[int] = None
        policy_action = ""
        original_command: Optional[str] = None
        rewritten_command: Optional[str] = None
        policy_warning = ""
        output = ""
        resolved_working_dir: Optional[str] = None
        effective_command = command
        timeout = timeout_seconds or self._timeout_seconds

        guard_error = self._guard_command(command)
        if guard_error:
            status = "blocked"
            error_message = guard_error
            return self._finalize_execution(
                command=command,
                working_dir=working_dir,
                timeout_seconds=timeout_seconds,
                status=status,
                exit_code=exit_code,
                error=error_message,
                started_at=start,
                output=guard_error,
                policy_action=policy_action,
                original_command=original_command,
                rewritten_command=rewritten_command,
            )

        approval_error = self._guard_approval(command)
        if approval_error:
            status = "approval_required"
            error_message = approval_error
            return self._finalize_execution(
                command=command,
                working_dir=working_dir,
                timeout_seconds=timeout_seconds,
                status=status,
                exit_code=exit_code,
                error=error_message,
                started_at=start,
                output=approval_error,
                policy_action="approval_required",
                original_command=original_command,
                rewritten_command=rewritten_command,
            )

        try:
            cwd = self._resolve_working_dir(working_dir)
        except Exception as exc:
            status = "error"
            error_message = str(exc)
            return self._finalize_execution(
                command=command,
                working_dir=working_dir,
                timeout_seconds=timeout_seconds,
                status=status,
                exit_code=exit_code,
                error=error_message,
                started_at=start,
                output=f"Error: {exc}",
                policy_action=policy_action,
                original_command=original_command,
                rewritten_command=rewritten_command,
            )
        resolved_working_dir = str(cwd)

        (
            effective_command,
            policy_warning,
            policy_block_message,
            policy_action,
            rewritten_command,
        ) = self._apply_playwright_policy(command)
        high_risk_warning, high_risk_action = self._apply_high_risk_policy(command)
        policy_warning = self._merge_policy_warning(policy_warning, high_risk_warning)
        policy_action = self._merge_policy_action(policy_action, high_risk_action)

        if effective_command != command:
            original_command = command

        if policy_block_message:
            status = "blocked"
            error_message = policy_block_message
            return self._finalize_execution(
                command=effective_command,
                working_dir=resolved_working_dir,
                timeout_seconds=timeout,
                status=status,
                exit_code=exit_code,
                error=error_message,
                started_at=start,
                output=policy_block_message,
                policy_action=policy_action,
                original_command=original_command,
                rewritten_command=rewritten_command,
            )

        proc = await asyncio.create_subprocess_shell(
            effective_command,
            cwd=str(cwd),
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )

        try:
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout)
        except asyncio.TimeoutError:
            proc.kill()
            await proc.communicate()
            status = "timeout"
            error_message = f"Timeout after {timeout}s"
            timeout_msg = f"Error: {error_message}"
            output = timeout_msg
            if policy_warning:
                output = f"{policy_warning}\n{timeout_msg}"
            return self._finalize_execution(
                command=effective_command,
                working_dir=resolved_working_dir,
                timeout_seconds=timeout,
                status=status,
                exit_code=exit_code,
                error=error_message,
                started_at=start,
                output=output,
                policy_action=policy_action,
                original_command=original_command,
                rewritten_command=rewritten_command,
            )

        exit_code = proc.returncode

        output = self._decode_output(stdout)
        if stderr:
            output = f"{output}\nSTDERR:\n{self._decode_output(stderr)}"

        if proc.returncode != 0:
            status = "error"
            error_message = f"Exit code: {proc.returncode}"
            output = f"{output}\nExit code: {proc.returncode}".strip()

        if policy_warning:
            output = f"{policy_warning}\n{output}".strip()

        return self._finalize_execution(
            command=effective_command,
            working_dir=resolved_working_dir,
            timeout_seconds=timeout,
            status=status,
            exit_code=exit_code,
            error=error_message,
            started_at=start,
            output=output,
            policy_action=policy_action,
            original_command=original_command,
            rewritten_command=rewritten_command,
        )

    def _guard_command(self, command: str) -> str | None:
        lowered = command.lower()
        for pattern in self._deny_patterns:
            if re.search(pattern, lowered):
                return "Error: Command blocked (dangerous pattern)"
        return None

    def _guard_approval(self, command: str) -> str | None:
        if bool(self._context.get("exec_approved")):
            return None

        lowered = command.lower()
        for pattern in self._approval_patterns:
            if re.search(pattern, lowered):
                compact = " ".join(command.strip().split())
                return (
                    "Approval required: this command is potentially destructive. "
                    f"Please confirm by sending `批准执行 {compact}`."
                )
        return None

    def _apply_playwright_policy(
        self, command: str
    ) -> tuple[str, str, str, str, Optional[str]]:
        if not self._is_non_cli_playwright_command(command):
            return command, "", "", "", None

        rewritten = self._rewrite_playwright_command(command)
        if self._playwright_command_policy == "off":
            return command, "", "", "playwright_off", rewritten

        if self._playwright_command_policy == "block":
            return (
                command,
                "",
                "Error: Command blocked (use playwright-cli instead of python/npx playwright)",
                "playwright_block",
                rewritten,
            )

        if rewritten:
            return (
                rewritten,
                f"Warning: Rewrote Playwright command to '{rewritten}'",
                "",
                "playwright_rewrite",
                rewritten,
            )

        return (
            command,
            "Warning: Non-playwright-cli command detected, prefer 'playwright-cli'.",
            "",
            "playwright_warn",
            None,
        )

    def _apply_high_risk_policy(self, command: str) -> tuple[str, str]:
        lowered = command.lower()
        for pattern in self._high_risk_patterns:
            if re.search(pattern, lowered):
                return (
                    "Warning: High-risk command detected. Review intent and inputs carefully.",
                    "high_risk_warn",
                )
        return "", ""

    def _merge_policy_warning(self, current: str, new_warning: str) -> str:
        if not current:
            return new_warning
        if not new_warning:
            return current
        if new_warning in current:
            return current
        return f"{current}\n{new_warning}"

    def _merge_policy_action(self, current: str, new_action: str) -> str:
        if not current:
            return new_action
        if not new_action:
            return current
        parts = [item.strip() for item in current.split(",") if item.strip()]
        if new_action in parts:
            return current
        parts.append(new_action)
        return ",".join(parts)

    def _normalize_result_max_chars(self, value: int | None) -> int | None:
        if value is None:
            return None
        try:
            normalized = int(value)
        except (TypeError, ValueError):
            return 4000
        if normalized <= 0:
            return None
        return normalized

    def _is_non_cli_playwright_command(self, command: str) -> bool:
        lowered = command.lower()
        if "playwright" not in lowered:
            return False
        return "playwright-cli" not in lowered

    def _rewrite_playwright_command(self, command: str) -> Optional[str]:
        collapsed = " ".join(command.strip().split())
        if re.fullmatch(
            r"(python(?:\.exe)?|py)\s+-m\s+playwright\s+--version",
            collapsed,
            flags=re.IGNORECASE,
        ):
            return "playwright-cli --version"

        if re.fullmatch(
            r"npx(?:\.cmd)?\s+playwright\s+--version",
            collapsed,
            flags=re.IGNORECASE,
        ):
            return "playwright-cli --version"

        if re.fullmatch(
            r"npx(?:\.cmd)?\s+playwright\s+install(?:\s+.*)?",
            collapsed,
            flags=re.IGNORECASE,
        ):
            return "playwright-cli install-browser"

        return None

    def _normalize_playwright_policy(self, policy: str) -> str:
        normalized = str(policy or "warn").strip().lower()
        if normalized in {"off", "warn", "block"}:
            return normalized
        return "warn"

    def _decode_output(self, data: bytes) -> str:
        if not data:
            return ""

        candidates: list[str] = ["utf-8", "utf-8-sig"]
        preferred = locale.getpreferredencoding(False)
        if preferred:
            candidates.append(preferred)
        candidates.extend(["gb18030", "cp936"])

        tried: set[str] = set()
        for encoding in candidates:
            normalized = encoding.lower()
            if normalized in tried:
                continue
            tried.add(normalized)
            try:
                return data.decode(encoding, errors="strict")
            except UnicodeDecodeError:
                continue

        fallback = preferred or "utf-8"
        return data.decode(fallback, errors="replace")

    def _resolve_working_dir(self, working_dir: Optional[str]) -> Path:
        if not working_dir:
            return self._workspace

        candidate = Path(working_dir).expanduser()
        if not candidate.is_absolute():
            candidate = (self._workspace / candidate).resolve()
        else:
            candidate = candidate.resolve()

        if self._restrict_to_workspace:
            if candidate != self._workspace and self._workspace not in candidate.parents:
                raise ValueError("Working directory is outside the workspace")

        return candidate

    def _finalize_execution(
        self,
        command: str,
        working_dir: Optional[str],
        timeout_seconds: Optional[int],
        status: str,
        exit_code: Optional[int],
        error: str,
        started_at: datetime,
        output: str,
        policy_action: str = "",
        original_command: Optional[str] = None,
        rewritten_command: Optional[str] = None,
    ) -> str:
        duration_ms = int((datetime.now(timezone.utc) - started_at).total_seconds() * 1000)
        output_path = self._write_output_capture(
            command=command,
            working_dir=working_dir,
            status=status,
            exit_code=exit_code,
            duration_ms=duration_ms,
            output=output,
            error=error,
        )
        self._write_audit(
            command=command,
            working_dir=working_dir,
            timeout_seconds=timeout_seconds,
            status=status,
            exit_code=exit_code,
            error=error,
            started_at=started_at,
            duration_ms=duration_ms,
            output_file=output_path,
            policy_action=policy_action,
            original_command=original_command,
            rewritten_command=rewritten_command,
        )
        rendered_output = self._truncate_result_output(output)
        if output_path:
            return self._append_evidence(
                output=rendered_output,
                command=command,
                exit_code=exit_code,
                duration_ms=duration_ms,
                output_file=output_path,
            )
        if self._codex_evidence_required and self._is_codex_command(command):
            note = "Warning: codex command output capture is required but not available."
            if rendered_output:
                return f"{rendered_output}\n{note}"
            return note
        return (rendered_output or "").strip()

    def _truncate_result_output(self, output: str) -> str:
        if self._result_max_chars is None:
            return (output or "").strip()
        text = output or ""
        if len(text) <= self._result_max_chars:
            return text.strip()
        preview = text[: self._result_max_chars].rstrip()
        return (
            f"{preview}\n\n[Output truncated]\n"
            f"shown_chars={self._result_max_chars}\n"
            f"total_chars={len(text)}"
        ).strip()

    def _write_output_capture(
        self,
        command: str,
        working_dir: Optional[str],
        status: str,
        exit_code: Optional[int],
        duration_ms: int,
        output: str,
        error: str,
    ) -> Optional[str]:
        if not self._should_capture_output(command):
            return None

        safe_session = self._sanitize_token(
            self._session_key or str(self._context.get("session_key", "") or "session")
        )
        now = datetime.now(timezone.utc)
        stamp = now.strftime("%Y%m%d_%H%M%S_%f")
        digest = hashlib.sha1(f"{command}|{now.isoformat()}".encode("utf-8")).hexdigest()[:8]
        filename = f"{stamp}_{safe_session}_{digest}.log"
        path = self._output_log_dir / filename
        self._output_log_dir.mkdir(parents=True, exist_ok=True)

        lines = [
            f"timestamp={now.isoformat()}",
            f"session_key={self._session_key or self._context.get('session_key', '')}",
            f"command={command}",
            f"working_dir={working_dir or ''}",
            f"status={status}",
            f"exit_code={'' if exit_code is None else exit_code}",
            f"duration_ms={duration_ms}",
            f"error={error}",
            "",
            "[Output]",
            output or "",
            "",
        ]
        path.write_text("\n".join(lines), encoding="utf-8")
        return str(path)

    def _append_evidence(
        self,
        output: str,
        command: str,
        exit_code: Optional[int],
        duration_ms: int,
        output_file: str,
    ) -> str:
        compact_command = " ".join(command.strip().split())
        evidence = [
            "[Evidence]",
            f"command={compact_command}",
            f"exit_code={'' if exit_code is None else exit_code}",
            f"duration_ms={duration_ms}",
            f"output_file={output_file}",
        ]
        if output:
            return f"{output.strip()}\n\n" + "\n".join(evidence)
        return "\n".join(evidence)

    def _should_capture_output(self, command: str) -> bool:
        if self._capture_full_output:
            return True
        return self._codex_evidence_required and self._is_codex_command(command)

    def _is_codex_command(self, command: str) -> bool:
        lowered = command.strip().lower()
        return bool(
            re.search(
                r"(^|[;&|]\s*)(?:[a-z]:[\\/][^;&|]*[\\/])?codex(?:\.cmd)?(?=\s|$)",
                lowered,
            )
        )

    def _sanitize_token(self, value: str) -> str:
        if not value:
            return "session"
        cleaned = re.sub(r"[^A-Za-z0-9_.-]+", "_", value)
        return cleaned.strip("._") or "session"

    def _write_audit(
        self,
        command: str,
        working_dir: Optional[str],
        timeout_seconds: Optional[int],
        status: str,
        exit_code: Optional[int],
        error: str,
        started_at: datetime,
        duration_ms: int,
        output_file: Optional[str] = None,
        policy_action: str = "",
        original_command: Optional[str] = None,
        rewritten_command: Optional[str] = None,
    ) -> None:
        now = datetime.now(timezone.utc)
        payload = {
            "timestamp": now.isoformat(),
            "duration_ms": duration_ms,
            "session_key": self._session_key or self._context.get("session_key", ""),
            "channel": self._context.get("channel"),
            "chat_id": self._context.get("chat_id"),
            "sender_id": self._context.get("sender_id"),
            "command": command,
            "working_dir": working_dir,
            "timeout_seconds": timeout_seconds or self._timeout_seconds,
            "status": status,
            "exit_code": exit_code,
            "error": error,
        }
        if policy_action:
            payload["policy_action"] = policy_action
        if original_command:
            payload["original_command"] = original_command
        if rewritten_command:
            payload["rewritten_command"] = rewritten_command

        if output_file:
            payload["output_file"] = output_file

        if self._audit_enabled:
            self._audit_path.parent.mkdir(parents=True, exist_ok=True)
            with self._audit_path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(payload, ensure_ascii=True) + "\n")

        if self._audit_sink:
            try:
                self._audit_sink(payload)
            except Exception:
                pass
