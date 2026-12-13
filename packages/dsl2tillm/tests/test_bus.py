import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from dsl2tillm.bus import dispatch
from dsl2tillm.handlers import _json_result, run_command, run_query


def test_health() -> None:
    result = dispatch("HEALTH")
    assert result.ok is True
    assert result.verb == "HEALTH"


def test_orient() -> None:
    result = dispatch("ORIENT")
    assert result.ok is True
    assert result.verb == "ORIENT"


def test_clients() -> None:
    result = dispatch("CLIENTS")
    assert result.ok is True
    assert "clients" in result.data


def test_actions() -> None:
    result = dispatch("ACTIONS")
    assert result.ok is True
    assert "DRIVE" in result.output


def test_validate_ecosystem() -> None:
    result = dispatch("VALIDATE")
    assert result.verb == "VALIDATE"


def test_resolve() -> None:
    result = dispatch('RESOLVE "aider: fix tests"')
    assert result.ok is True
    assert "DRIVE CLIENT aider" in result.output


def test_json_result_helper_and_unknown_verbs(tmp_path: Path) -> None:
    res = _json_result({"k": 1}, ok=False, output_payload=[{"a": 2}], error="boom")
    assert res.ok is False
    assert res.data == {"k": 1}
    assert json.loads(res.output) == [{"a": 2}]
    assert res.error == "boom"

    bad_q = run_query({"verb": "NOPE"}, workdir=tmp_path)
    assert bad_q.ok is False
    assert "unknown query verb" in (bad_q.error or "")

    bad_c = run_command({"verb": "NOPE"}, workdir=tmp_path)
    assert bad_c.ok is False
    assert "unknown command verb" in (bad_c.error or "")


def test_validate_client_and_docker_status_handlers(tmp_path: Path) -> None:
    ok_readiness = SimpleNamespace(
        ok=True,
        to_dict=lambda: {"ok": True, "errors": []},
    )
    err_readiness = SimpleNamespace(
        ok=False,
        to_dict=lambda: {"ok": False, "errors": ["missing binary"]},
    )
    with patch(
        "tillm.validation.validate_client_readiness",
        side_effect=[ok_readiness, err_readiness],
    ):
        r_ok = run_query({"verb": "VALIDATE", "client": "opencode"}, workdir=tmp_path)
        r_err = run_query({"verb": "VALIDATE", "client": "missing"}, workdir=tmp_path)
    assert r_ok.ok is True
    assert r_ok.error is None
    assert r_err.ok is False
    assert r_err.error == "missing binary"

    with patch("tillm.transports.docker.docker_service_status", return_value=[{"service": "api"}]):
        d_ok = run_query({"verb": "DOCKER_STATUS"}, workdir=tmp_path)
    assert d_ok.ok is True
    assert d_ok.data == {"services": [{"service": "api"}]}

    with patch("tillm.transports.docker.docker_service_status", return_value=[{"error": "down"}]):
        d_err = run_query({"verb": "DOCKER_STATUS"}, workdir=tmp_path)
    assert d_err.ok is False


def test_drive_and_drive_matrix_handlers(tmp_path: Path) -> None:
    drive_ok = SimpleNamespace(
        ok=True, message="done", to_dict=lambda: {"ok": True, "client": "aider"}
    )
    drive_err = SimpleNamespace(ok=False, message="failed drive", to_dict=lambda: {"ok": False})
    with patch("tillm.controller.drive_shell_llm", side_effect=[drive_ok, drive_err]):
        r_ok = run_command({"verb": "DRIVE", "client": "aider", "prompt": "hi"}, workdir=tmp_path)
        r_err = run_command({"verb": "DRIVE", "client": "aider", "prompt": "hi"}, workdir=tmp_path)
    assert r_ok.ok is True
    assert r_ok.error is None
    assert json.loads(r_ok.output) == {"ok": True, "client": "aider"}
    assert r_err.ok is False
    assert r_err.error == "failed drive"

    matrix_ok = SimpleNamespace(ok=True, message="ok", to_dict=lambda: {"ok": True, "runs": []})
    with patch("tillm.registry.resolve_client_ids", return_value=["aider"]), \
            patch("tillm.controller.drive_shell_llm_many", return_value=matrix_ok):
        m_res = run_command(
            {"verb": "DRIVE_MATRIX", "all_clients": True, "prompt": "hi"},
            workdir=tmp_path,
        )
    assert m_res.ok is True
    assert m_res.data == {"ok": True, "runs": []}
