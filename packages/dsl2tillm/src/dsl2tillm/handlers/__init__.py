"""Query and command handlers delegating to tillm core."""

from __future__ import annotations

import json
import os
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class HandlerResult:
    ok: bool
    output: str = ""
    data: dict[str, Any] = field(default_factory=dict)
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {"ok": self.ok, "output": self.output, "data": self.data, "error": self.error}


def _json_result(
    payload: dict[str, Any],
    *,
    ok: bool = True,
    output_payload: Any = None,
    error: str | None = None,
) -> HandlerResult:
    """Serialize handler payload consistently into a HandlerResult."""
    rendered = payload if output_payload is None else output_payload
    return HandlerResult(ok=ok, output=json.dumps(rendered, indent=2), data=payload, error=error)


def _outcome_result(outcome: Any) -> HandlerResult:
    return _json_result(
        outcome.to_dict(),
        ok=outcome.ok,
        error=None if outcome.ok else outcome.message,
    )


def run_query(
    payload: dict[str, Any], *, workdir: Path, default_file: str | None = None
) -> HandlerResult:
    verb = str(payload["verb"]).upper()
    handlers: dict[str, Callable[[dict[str, Any]], HandlerResult]] = {
        "HEALTH": lambda _p: _health(),
        "CLIENTS": lambda _p: _clients(),
        "ORIENT": lambda _p: _orient(),
        "ACTIONS": lambda _p: _actions(),
        "VALIDATE": _validate,
        "RESOLVE": _resolve,
        "DOCKER_STATUS": lambda _p: _docker_status(),
    }
    handler = handlers.get(verb)
    if handler is not None:
        return handler(payload)
    return HandlerResult(ok=False, error=f"unknown query verb: {verb}")


def run_command(
    payload: dict[str, Any],
    *,
    workdir: Path,
    default_file: str | None = None,
) -> HandlerResult:
    verb = str(payload["verb"]).upper()
    if verb == "DRIVE":
        return _drive(payload, workdir=workdir)
    if verb == "DRIVE_MATRIX":
        return _drive_matrix(payload, workdir=workdir)
    return HandlerResult(ok=False, error=f"unknown command verb: {verb}")


def _health() -> HandlerResult:
    from tillm.validation import ecosystem_status

    return _json_result(ecosystem_status())


def _clients() -> HandlerResult:
    from tillm.registry import detect_clients

    rows = detect_clients()
    return _json_result({"clients": rows}, output_payload=rows)


def _orient() -> HandlerResult:
    from tillm.registry import detect_clients

    return _json_result(
        {
            "backend": os.getenv("TILLM_BACKEND", "binary"),
            "compose_file": os.getenv("TILLM_COMPOSE_FILE", ""),
            "clients": detect_clients(),
        }
    )


def _actions() -> HandlerResult:
    from tillm.validation import TILLM_DRIVE_ACTIONS

    return _json_result(
        {"actions": sorted(TILLM_DRIVE_ACTIONS), "verbs": ["DRIVE", "DRIVE_MATRIX"]}
    )


def _validate(payload: dict[str, Any]) -> HandlerResult:
    from tillm.validation import ecosystem_status, validate_client_readiness

    client = payload.get("client")
    if client:
        result = validate_client_readiness(str(client))
        res_dict = result.to_dict()
        errors = res_dict.get("errors") or []
        return _json_result(res_dict, ok=result.ok, error=errors[0] if errors else None)
    eco = ecosystem_status()
    return _json_result(eco, ok=bool(eco.get("ok")))


def _resolve(payload: dict[str, Any]) -> HandlerResult:
    from nlp2tillm.to_dsl import to_dsl

    prompt = str(payload.get("prompt", ""))
    try:
        line = to_dsl(prompt)
    except Exception as exc:
        return HandlerResult(ok=False, error=str(exc))
    return HandlerResult(ok=True, output=line, data={"dsl": line, "prompt": prompt})


def _docker_status() -> HandlerResult:
    from tillm.transports.docker import docker_service_status

    rows = docker_service_status()
    ok = bool(rows) and "error" not in rows[0]
    return _json_result({"services": rows}, ok=ok, output_payload=rows)


def _drive(payload: dict[str, Any], *, workdir: Path) -> HandlerResult:
    from tillm.controller import ShellDriveRequest, drive_shell_llm

    project = Path(str(payload.get("project") or workdir))
    result = drive_shell_llm(
        ShellDriveRequest(
            client_id=str(payload["client"]),
            prompt=str(payload["prompt"]),
            project=project,
            execute=bool(payload.get("execute", False)),
            dry_run=bool(payload.get("dry_run", not payload.get("execute", False))),
            execute_profile=str(payload.get("profile", "default")),
            backend=str(payload.get("backend", "binary")),  # type: ignore[arg-type]
        )
    )
    return _outcome_result(result)


def _drive_matrix(payload: dict[str, Any], *, workdir: Path) -> HandlerResult:
    from tillm.controller import MultiShellDriveRequest, drive_shell_llm_many
    from tillm.registry import resolve_client_ids

    project = Path(str(payload.get("project") or workdir))
    if payload.get("all_clients"):
        client_ids = resolve_client_ids(
            all_clients=True, available_only=bool(payload.get("available_only", True))
        )
    else:
        client_ids = resolve_client_ids(
            clients=str(payload.get("clients", "")),
            available_only=bool(payload.get("available_only", True)),
        )
    matrix = drive_shell_llm_many(
        MultiShellDriveRequest(
            client_ids=client_ids,
            prompt=str(payload["prompt"]),
            project=project,
            execute=bool(payload.get("execute", False)),
            dry_run=bool(payload.get("dry_run", not payload.get("execute", False))),
            execute_profile=str(payload.get("profile", "default")),
            parallel=int(payload.get("parallel", 1)),
            fail_fast=bool(payload.get("fail_fast", False)),
            quorum=payload.get("quorum"),
            backend=str(payload.get("backend", "binary")),  # type: ignore[arg-type]
        )
    )
    return _outcome_result(matrix)
