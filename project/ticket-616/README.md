# Ticket 616: Expose --version flag in tillm CLI (#17)

- **ID**: ticket-616
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-08

## Goal and scope

Resolve `PYTHON-DIST-002` (`wellmanifest/python`) in `autogrammar/tillm` (`#17`) by exposing `--version`/`-V` on `tillm` and adding `tests/test_cli_version.py` under the `application` workstream.

## Acceptance criteria

- [x] AC-01: `tillm` exposes `--version` and `-V` flags and passes `tests/test_cli_version.py`.
- [x] AC-02: `wellman.python_pack_checker.check_python_pack` reports 0 `PYTHON-DIST-002` findings and governance checks pass (`GOV-PASS`).

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 52/100 |
| Complexity | M |
| Estimated effort | 51 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
