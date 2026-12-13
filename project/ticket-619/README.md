# Ticket 619: Reduce _intent_from_nlp2dsl complexity

- **ID**: ticket-619
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-13

## Goal and scope

Reduce `_intent_from_nlp2dsl` cyclomatic complexity from 15 to at most 14 without
changing NLP2DSL gating, fallback, client normalization or ShellIntent fields.

## Acceptance criteria

- [ ] AC-01: CC probe passes at max 14.
- [ ] AC-02: `tests/test_tillm.py` remains green.
