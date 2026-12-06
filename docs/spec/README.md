# Project specification (export, 6 Dec 2026)

Copy of the four-tab spec "Personal Digital Replica: Project Specification", written for a
skeptical professional developer who doesn't know the project: formal, third person, every
term defined at first use, decisions D-1..D-38 in the Overview (later ones in LocalLake
`docs/orbit/DECISIONS.md` and `docs/HANDOFF.md`).

1. [Overview](1-overview.md): summary, terms, goals, architecture, memory model, data
   intake, behaviour, privacy, evaluation, hardware, roadmap, risks, decisions, references.
   Alice edits this tab herself: keep her edits.
2. [Implementation](2-implementation.md): code inventory, plugin interface and hooks,
   modules, runtime flow, data contracts, storage, model serving, tests, milestones.
3. [Memory record](3-memory-record.md): ~40 fields in 10 groups, the 48-byte mental-state
   vector.
4. [Research candidates](4-research-candidates.md): every candidate and how it is tested (D-38).

Notes: the Overview is the doc's own Markdown export. Tabs 2 to 4 were converted from the
doc's PDF export, so table layout was rebuilt; the text is complete. Diagrams (architecture,
roadmap, runtime flow) could not be exported. Status is as of 5 Dec 2026; newer state
(D-39..D-50, M1 progress) is in `docs/HANDOFF.md`. Update the spec when big decisions change.
