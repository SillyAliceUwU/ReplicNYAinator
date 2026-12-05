# Working on ReplicNYAinator

## Privacy rule (from Alice, applies to every Claude session)

- Never read, print, open or commit memory contents: Hindsight banks, `exports/`, `maps/`, `data/`, `inbox/`,
  chat exports, diary files, or the private bank. Work from code, configs, logs, aggregate
  scores and synthetic data only.
- Tools that touch real data print counts and errors only, never message or memory text.
- Other people's private data is never sent anywhere. Everything runs locally.

## Layout

- Core: `src/replicnyainator/` (plugin interface, `replic` CLI). Plugins register through the
  `replicnyainator.plugins` entry-point group and stay importable on their own, so each can
  move to its own repo later.
- Tests: `pytest` (synthetic data). `REPLIC_TEST_DSN` enables the Postgres exporter test.

## Cross-project handoff

Design decisions shared with LocalLake live in `docs/orbit/` of SillyAliceUwU/LocalLake.
Read it at the start of a thread and update the Clone making section when you stop.
