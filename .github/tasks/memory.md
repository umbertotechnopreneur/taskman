# Engineering decisions

- RAM TaskMan is the active application. CPU TaskMan source is retained under `cputaskman/` and is excluded from active installers and workflows. See [AGENTS.md](../../AGENTS.md).
- Source setup uses an installed Python 3.11 or later. uv prepares the project's locked dependencies without downloading an interpreter. See the [source setup](../../ramtaskman/README.md#get-started).
