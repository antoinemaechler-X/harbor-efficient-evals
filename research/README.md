# Research

- [Current state](STATUS.md): latest findings, open questions, and next steps.
- [Project context](PROJECT_CONTEXT.md): goals, constraints, collaborators, and course milestones.
- [Papers](papers/README.md): reading list and where cached copies live.
- [Experiments](../experiments/README.md): protocols, results, and trace locations.

## Notes

| Topic | Note |
|---|---|
| Direction and scope | [Research brief](notes/research-brief.md) |
| Estimators and guarantees | [Statistical design](notes/statistical-design.md) |
| Prior work | [Annotated literature](notes/literature.md) |
| Harbor integration | [Architecture and contribution ideas](notes/harbor-integration.md) |
| Empirical and synthetic evidence | [Experiments and data audits](notes/experiments-and-data.md) |
| FAQ/PPI technical audit | [Derivations and oracle-policy check](notes/faq-oracle-check.md) |
| Available evaluation banks | [Data-source assessment](notes/evaluation-data-sources.md) |
| Dataset investigations | [Marin](notes/marin-data-feasibility.md), [OpenThoughts](notes/openthoughts-data-audit.md) |

## Sources and local files

`sources/downloads.json` records source URLs; `sources/cache-inventory.json`
records download dates and hashes; `sources/repositories.json` pins inspected
code revisions. The two `tracebench-terminus-*.json` files identify sampled
traces. These small provenance records belong in Git.

`cache/` holds downloaded papers, extracted text, web pages, and datasets.
`../vendor/` holds upstream code checkouts. Both are ignored local reference
material, not project implementations. Keep cached originals for reproducibility.

`python3 research/fetch_sources.py` fetches missing sources listed in the manifest;
`python3 research/snapshot_sources.py` validates them and rewrites the inventory.
Neither covers every later dataset download; dataset-specific manifests remain
alongside their caches.
