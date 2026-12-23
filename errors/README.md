# Error Catalog — autogrammar/tillm

Consumer error catalog required by the `wellmanifest/logs` standard for `autogrammar/tillm`.

## Controller Error Surface (`src/tillm/controller_errors.py`)

Operational control-plane failures in `src/tillm/` surface through the typed exception hierarchy rooted at `TillmError(RuntimeError)` plus standard CLI exit codes and provider/transport failures:

- `TillmError` — base exception for TILLM control failures.
- `UnknownClientError` — requested client is not registered in `client-registry.json`.
- `ClientUnavailableError` — registered client command is not available in `PATH`.
- `ClientNotReadyError` — registered client is missing binary, environment variables, or requested capability.
- `UnknownProfileError` — requested execute profile is not registered for the client.

## Emitted Structured Error Codes

| Code | Runbook | Summary |
| --- | --- | --- |

## Runbook Registration Rule

Per `wellmanifest/logs`, whenever `src/tillm/` introduces a custom structured error code `{CODE}`, register it in the table above with a corresponding `errors/{CODE}.md` runbook.
