# Ticket 628: Normalize OQLLM model ID for completion preflight

- **ID**: ticket-628
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-20

## Goal and scope

SESSION_EXECUTION_AUTHORIZATION: The owner asked to repair and change the
shared OQLLM default and Koru runtime. PLF-36334 revealed an actual completion
preflight failure with a provider-qualified OpenCode model. PLF-063 records the
bounded Tillm correction and protected publication.

The OQLLM wire ID is `deepseek/deepseek-v4.1-flash-1214`.
OpenCode must keep `oqllm/deepseek/deepseek-v4.1-flash-1214` in its CLI
argument. The completion preflight and model-list diagnosis must remove only
the OQLLM client prefix before communicating with the gateway. Other model
families and other providers retain their existing interpretation. The live
probe also rejects a one-token budget for the reasoning model. Use a short
explicit prompt with a bounded 64-token ceiling for OQLLM.

## Acceptance criteria

- [x] AC-01: Completion probes using an explicitly qualified or stored
  OQLLM model send the canonical wire ID and retain its vendor prefix.
- [x] AC-02: Existing unqualified IDs and other provider behavior are preserved.
- [ ] AC-03: Live-list diagnosis accepts the canonical listed model for a
  qualified OQLLM setting. Focused and complete tests pass, followed by
  independently verified publication.

Local validation: 227 passed, 2 optional network tests skipped in an isolated
network namespace; three synthetic live OQLLM completion preflights returned
HTTP 200 using the canonical DeepSeek 1214 ID. Ruff passes for modified files.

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
