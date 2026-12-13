# Ticket 623: Fix opencode execute_args to use --pure --auto

- **ID**: ticket-623
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-13

## Goal and scope

Resolve `autogrammar/tillm#24`: update the `opencode` client definition in
`src/tillm/registry.py` from `execute_args=("run", "--dangerously-skip-permissions")`
to `execute_args=("run", "--pure", "--auto")` (matching `opencode 1.19.6` CLI
flags) and update `tests/test_tillm.py` with an explicit regression check.

## Acceptance criteria

- [x] AC-01: `get_client_spec("opencode").execute_args == ("run", "--pure", "--auto")` and excludes `--dangerously-skip-permissions`.
- [x] AC-02: Full pytest suite and `./project/governance-check.sh` pass cleanly.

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
