# Ticket 622: Consolidate handler result data serialization for PLF-055

- **ID**: ticket-622
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-13

## Goal and scope

Consolidate repeated `data` serialization and `HandlerResult` construction across `packages/dsl2tillm/src/dsl2tillm/handlers/__init__.py` into `_json_result` / `_outcome_result` helpers without changing handler behavior (tracks Planfile `PLF-055`).

## Acceptance criteria

- [x] AC-01: Zero handler functions bind or mutate local `data` variables in `packages/dsl2tillm/src/dsl2tillm/handlers/__init__.py`.
- [x] AC-02: `packages/dsl2tillm/tests/`, `tests/`, and `ruff check` pass without regression.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 48/100 |
| Complexity | M |
| Estimated effort | 47 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
