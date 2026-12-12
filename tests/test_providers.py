"""Tests for the provider registry, token store, and env overlays."""

from __future__ import annotations

import json
import stat

import pytest

from tillm import providers as prov


@pytest.fixture(autouse=True)
def _isolated_store(tmp_path, monkeypatch):
    monkeypatch.setenv("TILLM_CONFIG_DIR", str(tmp_path / "tillm-config"))
    for spec in prov.iter_provider_specs():
        monkeypatch.delenv(spec.token_env, raising=False)
        for alt_env in spec.alt_token_envs:
            monkeypatch.delenv(alt_env, raising=False)
    monkeypatch.delenv("TILLM_PROVIDER", raising=False)
    from tillm import providers_store

    monkeypatch.setattr(providers_store, "_subllm_credential", lambda name: None)


class TestRegistry:
    def test_known_providers_present(self):
        ids = {s.id for s in prov.iter_provider_specs()}
        assert {"anthropic", "z.ai", "openrouter", "openai"} <= ids

    def test_alias_resolution(self):
        assert prov.normalize_provider_id("zai") == "z.ai"
        assert prov.normalize_provider_id("GLM") == "z.ai"
        assert prov.normalize_provider_id("or") == "openrouter"

    def test_unknown_provider_raises(self):
        with pytest.raises(prov.UnknownProviderError):
            prov.get_provider_spec("nope")

    def test_zai_compatible_with_claude_code_and_aider(self):
        spec = prov.get_provider_spec("z.ai")
        assert "claude-code" in spec.compatible_clients()
        assert "aider" in spec.compatible_clients()
        assert "opencode" in spec.compatible_clients()

    def test_openrouter_not_compatible_with_claude_code(self):
        spec = prov.get_provider_spec("openrouter")
        assert "claude-code" not in spec.compatible_clients()


class TestTokenStore:
    def test_save_and_resolve_roundtrip(self):
        path = prov.save_provider_token("z.ai", "sk-test-123", model="glm-4.7")
        assert prov.resolve_provider_token("z.ai") == "sk-test-123"
        assert prov.provider_default_model("z.ai") == "glm-4.7"
        mode = stat.S_IMODE(path.stat().st_mode)
        assert mode == 0o600, f"token store must be 0600, got {oct(mode)}"

    def test_env_var_wins_over_store(self, monkeypatch):
        prov.save_provider_token("z.ai", "stored-token")
        monkeypatch.setenv("ZAI_API_KEY", "env-token")
        assert prov.resolve_provider_token("z.ai") == "env-token"

    def test_store_is_valid_json_per_provider(self):
        prov.save_provider_token("z.ai", "a")
        prov.save_provider_token("openrouter", "b")
        data = json.loads(prov._config_path().read_text())
        assert data["z.ai"]["token"] == "a"
        assert data["openrouter"]["token"] == "b"


class TestEnvOverlay:
    def test_claude_code_via_zai(self):
        prov.save_provider_token("z.ai", "sk-zai")
        overlay = prov.provider_env_overlay("claude-code", "z.ai")
        assert overlay["ANTHROPIC_BASE_URL"] == "https://api.z.ai/api/anthropic"
        assert overlay["ANTHROPIC_AUTH_TOKEN"] == "sk-zai"
        assert overlay["ANTHROPIC_MODEL"] == "glm-5.3"

    def test_aider_via_zai_uses_openai_protocol(self):
        prov.save_provider_token("z.ai", "sk-zai")
        overlay = prov.provider_env_overlay("aider", "z.ai")
        assert overlay["OPENAI_API_KEY"] == "sk-zai"
        assert overlay["OPENAI_API_BASE"].startswith("https://api.z.ai/")

    def test_aider_via_openrouter(self):
        prov.save_provider_token("openrouter", "sk-or")
        overlay = prov.provider_env_overlay("aider", "openrouter")
        assert overlay["OPENAI_API_BASE"] == "https://openrouter.ai/api/v1"

    def test_claude_code_via_openrouter_rejected(self):
        prov.save_provider_token("openrouter", "sk-or")
        with pytest.raises(ValueError, match="protocol"):
            prov.provider_env_overlay("claude-code", "openrouter")

    def test_api_provider_without_token_rejected(self):
        with pytest.raises(ValueError, match="no token"):
            prov.provider_env_overlay("claude-code", "z.ai")

    def test_unmapped_client_rejected(self):
        with pytest.raises(ValueError, match="no provider protocol"):
            prov.provider_env_overlay("gemini-cli", "z.ai")

    def test_opencode_via_zai_exports_native_token_env(self):
        prov.save_provider_token("z.ai", "sk-zai")
        overlay = prov.provider_env_overlay("opencode", "z.ai")
        assert overlay["OPENAI_API_KEY"] == "sk-zai"
        assert overlay["OPENAI_BASE_URL"] == "https://api.z.ai/api/coding/paas/v4"
        assert overlay["ZAI_API_KEY"] == "sk-zai"
        assert overlay["ZHIPU_API_KEY"] == "sk-zai"
        assert overlay["ZAI_CODING_API_KEY"] == "sk-zai"


class TestTokenResolutionOrder:
    def test_subllm_beats_stored_token(self, monkeypatch):
        from tillm import providers_store

        monkeypatch.setattr(
            providers_store, "_subllm_credential", lambda name: "subllm-token"
        )
        prov.save_provider_token("z.ai", "stored-token")
        assert prov.resolve_provider_token("z.ai") == "subllm-token"

    def test_env_var_beats_subllm(self, monkeypatch):
        from tillm import providers_store

        monkeypatch.setattr(
            providers_store, "_subllm_credential", lambda name: "subllm-token"
        )
        monkeypatch.setenv("ZAI_API_KEY", "env-token")
        assert prov.resolve_provider_token("z.ai") == "env-token"

    def test_zai_coding_env_fallback(self, monkeypatch):
        monkeypatch.setenv("ZAI_CODING_API_KEY", "coding-token")
        prov.save_provider_token("z.ai", "stored-token")
        assert prov.resolve_provider_token("z.ai") == "coding-token"

    def test_zai_coding_env_loses_to_subllm(self, monkeypatch):
        from tillm import providers_store

        monkeypatch.setattr(
            providers_store, "_subllm_credential", lambda name: "subllm-token"
        )
        monkeypatch.setenv("ZAI_CODING_API_KEY", "coding-token")
        assert prov.resolve_provider_token("z.ai") == "subllm-token"


class TestRequestProviderResolution:
    def test_explicit_wins(self, monkeypatch):
        monkeypatch.setenv("TILLM_PROVIDER", "openrouter")
        assert prov.resolve_request_provider("zai") == "z.ai"

    def test_env_fallback(self, monkeypatch):
        monkeypatch.setenv("TILLM_PROVIDER", "zai")
        assert prov.resolve_request_provider(None) == "z.ai"

    def test_none_when_unset(self):
        assert prov.resolve_request_provider(None) is None


class TestDrivePlanIntegration:
    def test_plan_carries_provider_overlay(self, tmp_path, monkeypatch):
        from tillm.controller import ShellDriveRequest, build_drive_plan

        prov.save_provider_token("z.ai", "sk-zai")
        monkeypatch.setattr(
            "tillm.controller._resolve_command", lambda spec: "/usr/bin/claude"
        )
        request = ShellDriveRequest(
            client_id="claude-code",
            prompt="hello",
            project=tmp_path,
            provider="z.ai",
        )
        plan = build_drive_plan(request)
        assert plan.env_overlay["ANTHROPIC_BASE_URL"] == "https://api.z.ai/api/anthropic"
        assert plan.env_overlay["ANTHROPIC_AUTH_TOKEN"] == "sk-zai"

    def test_plan_no_provider_no_overlay(self, tmp_path, monkeypatch):
        from tillm.controller import ShellDriveRequest, build_drive_plan

        monkeypatch.setattr(
            "tillm.controller._resolve_command", lambda spec: "/usr/bin/claude"
        )
        plan = build_drive_plan(
            ShellDriveRequest(client_id="claude-code", prompt="x", project=tmp_path)
        )
        assert plan.env_overlay == {}


class TestProbe:
    def test_probe_without_token_fails_fast(self):
        result = prov.probe_provider("z.ai")
        assert result.ok is False
        assert "no token" in result.detail

    def test_openrouter_probe_sends_application_headers(self, monkeypatch):
        prov.save_provider_token("openrouter", "sk-or")
        monkeypatch.setenv("OPENROUTER_APP_NAME", "tillm-test")
        monkeypatch.setenv("OPENROUTER_APP_URL", "https://example.test/tillm")
        calls = []

        def fake_http(url, **kwargs):
            calls.append((url, kwargs))
            return 200, '{"data": []}'

        monkeypatch.setattr(prov, "_http_json", fake_http)
        result = prov.probe_provider("openrouter")

        assert result.ok is True
        headers = calls[0][1]["headers"]
        assert headers["HTTP-Referer"] == "https://example.test/tillm"
        assert headers["X-OpenRouter-Title"] == "tillm-test"

    def test_probe_anthropic_endpoint_success(self, monkeypatch):
        prov.save_provider_token("z.ai", "sk-zai")
        calls: list[str] = []

        def fake_http(url, **kwargs):
            calls.append(url)
            return 200, '{"content": [{"text": "ok"}]}'

        monkeypatch.setattr(prov, "_http_json", fake_http)
        result = prov.probe_provider("z.ai")
        assert result.ok is True
        assert result.model == "glm-5.3"
        assert calls and "api.z.ai/api/anthropic" in calls[0]

    def test_probe_auth_rejection_reported(self, monkeypatch):
        prov.save_provider_token("z.ai", "bad")
        monkeypatch.setattr(prov, "_http_json", lambda *a, **k: (401, "unauthorized"))
        result = prov.probe_provider("z.ai")
        assert result.ok is False
        assert "auth rejected" in result.detail

    def test_probe_model_fallback(self, monkeypatch):
        prov.save_provider_token("z.ai", "sk")
        responses = iter([(404, "model not found"), (200, "ok")])
        monkeypatch.setattr(prov, "_http_json", lambda *a, **k: next(responses))
        result = prov.probe_provider("z.ai")
        assert result.ok is True
        assert result.model == "glm-4.7"


class TestImplicitProviderSafety:
    """A stored default / env provider must never break unmapped clients."""

    def test_stored_default_skips_unmapped_client(self, tmp_path, monkeypatch):
        from tillm.controller import ShellDriveRequest, build_drive_plan

        prov.save_provider_token("z.ai", "sk")
        prov.set_default_provider("z.ai")
        monkeypatch.setattr(
            "tillm.controller._resolve_command", lambda spec: "/usr/bin/gemini"
        )
        plan = build_drive_plan(
            ShellDriveRequest(client_id="gemini-cli", prompt="x", project=tmp_path)
        )
        assert plan.env_overlay == {}  # implicit provider skipped, no crash

    def test_stored_default_applies_to_compatible_client(self, tmp_path, monkeypatch):
        from tillm.controller import ShellDriveRequest, build_drive_plan

        prov.save_provider_token("z.ai", "sk")
        prov.set_default_provider("z.ai")
        monkeypatch.setattr(
            "tillm.controller._resolve_command", lambda spec: "/usr/bin/claude"
        )
        plan = build_drive_plan(
            ShellDriveRequest(client_id="claude-code", prompt="x", project=tmp_path)
        )
        assert plan.env_overlay["ANTHROPIC_AUTH_TOKEN"] == "sk"

    def test_explicit_provider_still_raises_for_unmapped_client(
        self, tmp_path, monkeypatch
    ):
        from tillm.controller import ShellDriveRequest, build_drive_plan

        prov.save_provider_token("z.ai", "sk")
        monkeypatch.setattr(
            "tillm.controller._resolve_command", lambda spec: "/usr/bin/gemini"
        )
        with pytest.raises(ValueError, match="no provider protocol"):
            build_drive_plan(
                ShellDriveRequest(
                    client_id="gemini-cli", prompt="x", project=tmp_path, provider="z.ai"
                )
            )


class TestLiveModelListing:
    def test_live_list_sorted_newest_first(self, monkeypatch):
        prov.save_provider_token("openrouter", "sk")
        payload = '{"data": [{"id": "old-model", "created": 100}, {"id": "new-model", "created": 900}]}'
        monkeypatch.setattr(prov, "_http_json", lambda *a, **k: (200, payload))
        listing = prov.list_provider_models("openrouter")
        assert listing.source == "live"
        assert listing.models == ("new-model", "old-model")

    def test_fallback_to_curated_on_failure(self, monkeypatch):
        prov.save_provider_token("z.ai", "sk")
        monkeypatch.setattr(prov, "_http_json", lambda *a, **k: (500, "boom"))
        listing = prov.list_provider_models("z.ai")
        assert listing.source == "curated"
        assert "glm-4.7" in listing.models

    def test_no_token_falls_back_to_curated(self):
        listing = prov.list_provider_models("z.ai")
        assert listing.source == "curated"


class TestProbeUsesConfiguredModel:
    def test_stored_model_probed_first(self, monkeypatch):
        prov.save_provider_token("z.ai", "sk", model="glm-5.2")
        seen: list[dict] = []

        def fake_http(url, **kwargs):
            seen.append(kwargs.get("payload") or {})
            return 200, "ok"

        monkeypatch.setattr(prov, "_http_json", fake_http)
        result = prov.probe_provider("z.ai")
        assert result.ok and result.model == "glm-5.2"
        assert seen[0]["model"] == "glm-5.2"


class TestDiagnostics:
    def test_diagnose_flags_model_rejected_with_working_fallback(self, monkeypatch):
        prov.save_provider_token("z.ai", "sk", model="glm-9.9")

        def fake_http(url, method="GET", headers=None, payload=None, timeout=20.0):
            if url.endswith("/models"):
                return 500, "no live list"
            if payload and payload.get("model") == "glm-9.9":
                return 404, "model not found"
            return 200, "ok"

        monkeypatch.setattr(prov, "_http_json", fake_http)
        diagnosis = prov.diagnose_provider("z.ai")
        codes = {item.code: item for item in diagnosis.items}
        assert "model_rejected" in codes
        assert "--model" in codes["model_rejected"].fix
        assert diagnosis.ok is False

    def test_diagnose_missing_token(self):
        diagnosis = prov.diagnose_provider("deepseek")
        codes = {item.code: item.level for item in diagnosis.items}
        assert codes.get("token") == "fail"
        assert diagnosis.ok is False

    def test_diagnose_healthy_provider(self, monkeypatch):
        prov.save_provider_token("z.ai", "sk", model="glm-5.2")
        payload = '{"data": [{"id": "glm-5.2", "created": 2}, {"id": "glm-4.7", "created": 1}]}'

        def fake_http(url, method="GET", headers=None, payload_arg=None, timeout=20.0, **kw):
            if url.endswith("/models"):
                return 200, payload
            return 200, "ok"

        monkeypatch.setattr(prov, "_http_json", fake_http)
        diagnosis = prov.diagnose_provider("z.ai")
        assert diagnosis.ok, [vars(i) for i in diagnosis.items]


class TestProviderOrder:
    def test_order_skips_subscription_for_aider(self, monkeypatch):
        monkeypatch.setenv("TILLM_PROVIDER_ORDER", "subscription,z.ai,openrouter")
        prov.save_provider_token("z.ai", "sk-zai")
        monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or")
        attempts = prov.resolve_provider_drive_attempts("aider")
        assert attempts == ("z.ai", "openrouter")

    def test_order_includes_subscription_for_claude_code(self, monkeypatch):
        monkeypatch.setenv("TILLM_PROVIDER_ORDER", "subscription,z.ai,openrouter")
        prov.save_provider_token("z.ai", "sk-zai")
        monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or")
        attempts = prov.resolve_provider_drive_attempts("claude-code")
        assert attempts[0] == prov.SUBSCRIPTION_DRIVE_PROVIDER
        assert "z.ai" in attempts
        assert "openrouter" in attempts

    def test_explicit_provider_disables_order(self, monkeypatch):
        monkeypatch.setenv("TILLM_PROVIDER_ORDER", "subscription,z.ai,openrouter")
        attempts = prov.resolve_provider_drive_attempts(
            "aider",
            explicit_provider="openrouter",
        )
        assert attempts == ("openrouter",)

    def test_exhaustion_detection(self):
        assert prov.is_provider_exhaustion(stderr="429 Weekly/Monthly Limit Exhausted")
        assert prov.is_provider_exhaustion(stderr="402 requires more credits")
        assert not prov.is_provider_exhaustion(stderr="file not found")

    def test_resolve_drive_model_swaps_openrouter_prefix_on_zai(self):
        model = prov.resolve_drive_model(
            "aider",
            "z.ai",
            "openrouter/deepseek/deepseek-v4-pro",
        )
        assert model == "glm-5.3"

    def test_resolve_drive_model_prefixes_provider_for_opencode(self):
        assert prov.resolve_drive_model("opencode", "z.ai", None) == "zai/glm-5.3"
        assert prov.resolve_drive_model("opencode", "z.ai", "glm-5.3") == "zai/glm-5.3"
        assert (
            prov.resolve_drive_model("opencode", "z.ai", "zai/glm-5.3") == "zai/glm-5.3"
        )
        assert (
            prov.resolve_drive_model("opencode", "openrouter", "z-ai/glm-5.3")
            == "openrouter/z-ai/glm-5.3"
        )

    def test_resolve_drive_model_opencode_swaps_foreign_provider_prefix(self):
        # A foreign-qualified model is preserved for openrouter; the provider
        # rejects an unknown vendor instead of silently running the default.
        prov.save_provider_token("openrouter", "tok", model="z-ai/glm-5.3")
        assert (
            prov.resolve_drive_model("opencode", "openrouter", "zai/glm-5.2")
            == "openrouter/zai/glm-5.2"
        )
        assert (
            prov.resolve_drive_model("opencode", "openrouter", "glm-5.3")
            == "openrouter/glm-5.3"
        )
        assert (
            prov.resolve_drive_model("opencode", "z.ai", "openrouter/z-ai/glm-5.3")
            == "zai/glm-5.3"
        )

    def test_resolve_drive_model_opencode_preserves_openrouter_vendor_id(self):
        assert (
            prov.resolve_drive_model(
                "opencode", "openrouter", "deepseek/deepseek-v4.1-flash-1017"
            )
            == "openrouter/deepseek/deepseek-v4.1-flash-1017"
        )


class TestProviderOrder:
    """Persisted fallback queue: `tillm provider order`."""

    def test_set_normalizes_aliases_dedupes_and_roundtrips(self):
        prov.set_provider_order(["subscription", "zai", "GLM", "minimax"])
        assert prov.get_stored_provider_order() == ("subscription", "z.ai", "minimax")

    def test_unknown_token_raises(self):
        with pytest.raises(prov.UnknownProviderError):
            prov.set_provider_order(["z.ai", "nope"])

    def test_clear(self):
        prov.set_provider_order(["z.ai"])
        prov.set_provider_order([])
        assert prov.get_stored_provider_order() == ()

    def test_stored_order_drives_attempts_when_env_unset(self, monkeypatch):
        monkeypatch.delenv("TILLM_PROVIDER_ORDER", raising=False)
        prov.save_provider_token("z.ai", "tok")
        prov.set_provider_order(["subscription", "z.ai", "minimax"])
        attempts = prov.resolve_provider_drive_attempts("claude-code")
        # minimax dropped: no token → not compatible
        assert attempts == (prov.SUBSCRIPTION_DRIVE_PROVIDER, "z.ai")

    def test_env_order_wins_over_stored(self, monkeypatch):
        prov.save_provider_token("z.ai", "tok")
        prov.save_provider_token("deepseek", "tok2")
        prov.set_provider_order(["z.ai"])
        monkeypatch.setenv("TILLM_PROVIDER_ORDER", "deepseek")
        assert prov.resolve_provider_drive_attempts("claude-code") == ("deepseek",)

    def test_order_preserved_alongside_default_provider(self):
        prov.set_default_provider("z.ai")
        prov.set_provider_order(["z.ai", "openrouter"])
        assert prov.get_default_provider() == "z.ai"
        assert prov.get_stored_provider_order() == ("z.ai", "openrouter")
