# Compatibility and migration

## Prerequisites

- Dataclasses, exceptions, and warnings
- Testing and basic release-management concepts

## Outcomes

- Replace a stringly typed legacy API with a validated modern value object.
- Preserve legacy behavior through a narrow adapter that warns at the caller.
- Test old and new paths, including malformed input and warning categories.
- Choose deliberately between feature detection and version checks.

## Mastery gate

Modernize an unseen legacy parser without breaking its existing call shape. Ship a tested compatibility shim with an actionable deprecation warning, document supported versions and removal policy using only verified project facts, and justify each capability or version branch.
