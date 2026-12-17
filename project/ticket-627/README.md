# Ticket 627: Retire the failing trigger-org-sync workflow (central metadata sync covers it)

- **ID**: ticket-627
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: PUBLICATION
- **Created**: 2026-12-17

## Goal and scope

Planfile semcod/.github PLF-001. `trigger-org-sync.yml` dispatched
`org-repo-changed` to semcod/.github with `secrets.ORG_SYNC_PAT`. That secret
is not set here, so every run failed with "Parameter token or opts.auth is
required". [semcod/.github PR #10](https://github.com/semcod/.github/pull/10)
enrolled autogrammar/tillm in the central metadata-only sync. Its apply run on
2026-12-17 succeeded and an API readback confirmed that the description,
homepage and existing topics were kept. This ticket deletes the redundant
failing trigger.

## Acceptance criteria

- [x] AC-01: The failing consumer trigger is removed, the central sync covers the repository, and governance validation passes.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 56/100 |
| Complexity | M |
| Estimated effort | 47 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
