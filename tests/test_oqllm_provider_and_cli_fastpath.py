"""Tests for the local OQLLM provider and the read-only CLI fast path."""

from __future__ import annotations

import pytest


def test_oqllm_provider_spec_registered() -> None:
    from tillm.providers import get_provider_spec, normalize_provider_id

    spec = get_provider_spec("oqllm")
    assert spec.id == "oqllm"
    assert spec.kind == "local"
    assert spec.token_env.startswith("OQLLM_")
    assert spec.openai_base_url == "http://127.0.0.1:11437/v1"
    assert spec.default_model == "deepseek-v4.1-flash-1017"
    assert normalize_provider_id("oqllm-proxy") == "oqllm"


def test_opencode_oqllm_dry_run_plan_without_token(tmp_path, monkeypatch) -> None:
    from tillm import providers_store
    from tillm.controller import ShellDriveRequest, build_drive_plan, drive_shell_llm

    monkeypatch.delenv("OQLLM_API_KEY", raising=False)
    monkeypatch.setattr(providers_store, "_subllm_credential", lambda name: None)
    monkeypatch.setenv("TILLM_ENV2LLM", "0")
    monkeypatch.setattr(
        "tillm.controller._resolve_command", lambda spec: "/usr/bin/opencode"
    )

    request = ShellDriveRequest(
        client_id="opencode",
        prompt="ping",
        project=tmp_path,
        provider="oqllm",
        model="deepseek-v4.1-flash-1017",
        dry_run=True,
    )
    plan = build_drive_plan(request)

    assert plan.env_overlay["OPENAI_API_BASE"] == "http://127.0.0.1:11437/v1"
    assert plan.env_overlay["OPENAI_BASE_URL"] == "http://127.0.0.1:11437/v1"
    assert plan.env_overlay["OPENAI_API_KEY"] == "local"

    result = drive_shell_llm(request)
    assert result.ok is True
    assert "oqllm/deepseek-v4.1-flash-1017" in result.command


@pytest.mark.parametrize("argv", [["clients"], ["providers"]])
def test_read_only_commands_skip_bootstrap(argv, monkeypatch, capsys) -> None:
    from tillm import cli

    calls: list[object] = []

    def _record_bootstrap(project=None, **kwargs):
        calls.append(project)
        return {}

    monkeypatch.setattr(cli, "bootstrap_project_env", _record_bootstrap)

    assert cli.main(argv) == 0
    capsys.readouterr()
    assert calls == []


@pytest.mark.parametrize(
    ("explicit", "stored", "expected"),
    [
        ("oqllm/deepseek/deepseek-v4.1-flash-1214", "", "deepseek/deepseek-v4.1-flash-1214"),
        (None, "oqllm/deepseek/deepseek-v4.1-flash-1214", "deepseek/deepseek-v4.1-flash-1214"),
        ("deepseek/deepseek-v4.1-flash-1214", "", "deepseek/deepseek-v4.1-flash-1214"),
        ("deepseek-v4.1-flash-1017", "", "deepseek-v4.1-flash-1017"),
    ],
)
def test_oqllm_completion_preflight_uses_wire_model(monkeypatch, explicit, stored, expected):
    from tillm import providers, providers_probe

    payloads = []
    monkeypatch.setattr(providers_probe, "resolve_provider_token", lambda _: "local")
    monkeypatch.setattr(providers_probe, "provider_default_model", lambda _: stored)

    def fake_http(url, *, payload, **kwargs):
        assert url == "http://127.0.0.1:11437/v1/chat/completions"
        payloads.append(payload)
        return 200, "{}"

    monkeypatch.setattr(providers, "_http_json", fake_http)
    result = providers.probe_provider_completion("oqllm", model=explicit)

    assert result.ok
    assert payloads[0]["model"] == expected
    assert payloads[0]["max_tokens"] == 64
    assert payloads[0]["messages"] == [{"role": "user", "content": "Reply only OK."}]
    assert result.model == expected


def test_oqllm_diagnosis_accepts_qualified_configured_model(monkeypatch):
    from tillm import providers, providers_probe

    wire = "deepseek/deepseek-v4.1-flash-1214"
    monkeypatch.setattr(providers_probe, "resolve_provider_token", lambda _: "local")
    monkeypatch.setattr(
        providers_probe, "stored_provider_entry", lambda _: {"model": f"oqllm/{wire}"}
    )

    def fake_http(url, **kwargs):
        assert url.endswith("/models")
        return 200, '{"data":[{"id":"deepseek/deepseek-v4.1-flash-1214"}]}'

    monkeypatch.setattr(providers, "_http_json", fake_http)
    diagnosis = providers.diagnose_provider("oqllm")

    assert all(item.code != "model_unknown" for item in diagnosis.items)
