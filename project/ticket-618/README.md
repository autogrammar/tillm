# Ticket 618: Export client registry as packaged JSON

- **ID**: ticket-618
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-13

## Goal and scope

Export the declarative shell-client registry as `tillm.client-registry/v1` via
`registry_document()` and ship the identical `src/tillm/client-registry.json`
in the wheel, so downstream projects can consume ids, commands and aliases.

## Acceptance criteria

- [ ] AC-01: `registry_document()` returns schema `tillm.client-registry/v1`.
- [ ] AC-02: packaged JSON matches the document and is included in package data.
- [ ] AC-03: existing registry API and tests remain green.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.
