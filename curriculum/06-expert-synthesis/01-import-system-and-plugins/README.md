# Import system and plugins

## Prerequisites

- Functions, exceptions, protocols, and testing
- Basic package and import syntax

## Outcomes

- Load explicitly named plugins and discover modules within an importable package.
- Validate a runtime plugin contract while retaining static protocol annotations.
- Return deterministic results and aggregate import or validation failures by module name.
- Keep import paths and registries under caller control.

## Mastery gate

Given an unseen package containing valid, malformed, and failing modules, build a local plugin registry without modifying `sys.path`. Show that valid plugins remain usable, every failure identifies its module, and repeated discovery returns the same ordering.
