# REVIEW-X — auditable evidence claims

REVIEW-X evaluates explicitly declared descriptive count claims within a **fixed eligible evidence register**. It reports attainable match-count bounds, conditional claim states, and sensitivity to withdrawal of disjoint evidence blocks. Unknown is not negative. No search-completeness, semantic-coding, causal-effect or study-quality certificate is implied.

## Current research reproducibility — R55–R58

The [R58 computational companion](reproducibility/r58/README.md) contains the public-eligible recent contributions: balanced allocation, compact robust comparison, exact Jupyter budget frontier (147 budgets), optimum witness families, same-cost replacement checks, and the v2.2 source-replay candidate. The original public application and earlier pinned snapshots remain unchanged. Run `python reproducibility/r58/verify_aggregates.py` from the repository root for the aggregate-only checks. Source-linked private registers, restricted third-party material and the author-review manuscript are not included; the code license remains pending. See the companion README for scope and replay prerequisites.

## Try the application

- **[Open REVIEW-X in your browser](https://shaikhamalkawi-ux.github.io/review-x-evidence-certification/)** — the primary HTML application, no installation or Python required. GitHub Pages reported successful deployment on 6 December 2026 (scientific snapshot `4fd582fe92bbc89523ec423e7e2136c521776c21`); the project owner confirmed both public links open.
- **[Full CSV audit](https://shaikhamalkawi-ux.github.io/review-x-evidence-certification/claim-audit.html)** — the preserved R18 portable HTML. It can also be opened as the downloaded `docs/claim-audit.html` offline. Load the example or import a CSV, confirm the fixed cohort, calculate and export a JSON certificate. Calculations run locally; the exported certificate contains the register and source locators, so share only permitted material.
- **Quick start:** the guided page starts with four verified nonmatches and one unknown. Change the last code to 0 or 1 and compare the count bounds and gap status. Switch to the published education case to compare pre-check and post-check bounds. It is a fixed four-reference reconciliation, not a claim about every paper in the discipline.
- **[Pinned scientific snapshot](https://github.com/shaikhamalkawi-ux/review-x-evidence-certification/tree/4fd582fe92bbc89523ec423e7e2136c521776c21)** — original public code/data snapshot used for the manuscript; Python is for scientific replay and independent certificate checking, not the primary interface.

## Workspace 2.0 (interface update)

The public home page retains the original five-paper example and adds a single-claim register builder (1–50 units), source locators, shared disjoint block IDs, custom thresholds, a count/share dashboard, decisive-block and withdrawal-witness details, a verification task table, canonical JSON/CSV exports, a readable text report, and print/PDF. The original R18 full CSV tool and its certificate schema/engine remain unchanged. For aggregate counts only, open [Aggregate evidence audit](https://shaikhamalkawi-ux.github.io/review-x-evidence-certification/margins.html). It implements the already documented R40/R41 intersection bounds, including the 89-study stratified case and the raw 27-cluster case. Aggregate exports are distinct from row-register certificates; hypothetical endpoint tables are not observed studies. No server-side processing or new scientific results. Use the pinned scientific snapshot for the paper’s calculations.

## Simulation Lab (R46 exploratory checkpoint)

[Open the Simulation Lab](https://shaikhamalkawi-ux.github.io/review-x-evidence-certification/simulation.html) for a live six-package teaching example and an explorer of all 96 tested factorial cells (12 paired replicates, five policies). These are assumed time/availability scenarios, not measured reviewer effort or new results in the R44 manuscript. The original R18 certificate engine is unchanged. See [the R46 protocol and reproducibility files](cases/dynamic_verification/README.md). Comparisons include losses and separate corpus counts; no universal scheduling superiority is claimed.

## Verify the application and worked examples

Python 3.10+ for the portable tool and worked cases (replay validated with Python 3.13.5). All three commands below use the standard library. Use a new output directory.

```sh
python portable/src/portable.py portable/examples/quick_start.csv my_audit --confirm-fixed-cohort
python portable/src/verify_certificate.py my_audit/certificate.json
python portable/src/verify_certificate.py portable/outputs/archived/certificate.json
```

For the **900-case SYNERGY replay**, exact CC0 label tables and archived source metadata are supplied. Run `python cases/synergy/src/replay.py`, `python cases/synergy/src/verify_replay.py`, and `python cases/synergy/src/test_gap_register.py`. The 900 overlapping masking cases are retrospective diagnostics, not independent reviews or measured human time savings. The large full/partial registers and task lists are regenerated by the replay, rather than stored twice. The 0 certificate errors and 9 observed-only errors are conditional on archived labels and masks; read counts tie the sound sequential comparator.

For the education worked case run `python portable/cases/education/build_register.py my_education_audit` (use a fresh output directory); the before/after registers are included under `docs/examples/`. Run the separate certificate verifier on the included JSONs. For the Learned Publishing example run `python cases/publishing_margins/audit_published_margins.py` followed by `python cases/publishing_margins/verify_endpoints.py`. This uses selected factual aggregate counts, not the unavailable author-level supplement; exact linked intersections are not inferred. See source-specific provenance.

`python verify_public.py` verifies the public release manifest, original CC0 labels, portable engine identity, and selected certificates. `python tests/run_selected_replay.py` executes the included teaching, archived and education cases, SYNERGY replay and the aggregate-only example in a temporary copy, without modifying the release. `python tests/test_workspace.py` tests the added workspace and aggregate formulas against independent enumeration and the frozen case outputs. `python tests/test_guided_browser.py` runs guided-demo browser checks and cross-runtime oracle checks (optional Playwright + Chromium). The preserved portable conformance script `portable/src/test_portable.py` and `portable/src/test_portable_browser.py` require the local test setup; see `REPRODUCIBILITY.md`.

## Contents and limits

- `docs/`: static website; beginner demo, full audited tool and importable CSVs.
- `portable/`: exact R18 Python/JavaScript implementation and verifier, including derived archived gap registers, education worked case and certificates.
- `cases/synergy/`: three original CC0 label tables and selected replay outputs, source metadata and code.
- `cases/publishing_margins/`: R41 conditional aggregate-count example and independent endpoint checker.
- `cases/context/`: source-dependent R40/R40R1 code, aggregate results and two hypothetical completion witnesses. Exact source snapshots are not redistributed; see acquisition note. This case does **not** run without its locked original inputs.
- Historical R26 code-only archive (218 files) and private reconstruction materials are retained outside this public release. The initial broad historical-tree upload was not completed; this repository instead exposes the reviewed current application, analysis code and selected self-contained worked cases. The original historical archive identity gate is preserved, not bypassed. A public DOI and a final release tag have not yet been assigned.
- `provenance/`: source rights, attribution, acquisition instructions and release-scope boundaries.

The public scientific snapshot was prepared with manuscript R41. The later R42 journal-adaptation candidate cites this snapshot and the deployed HTML application; numerical methods and results are unchanged. The original R18 engine has not been changed; the expanded beginner interface calls it directly. Neither a published manuscript nor journal acceptance is asserted. This public-release tree contains no third-party full texts, private PDFs, private Drive links, author-review manuscript, author contacts, credentials, or private research ZIPs.

## Citation and license

Cite the REVIEW-X manuscript once bibliographic metadata are finalized, and the exact repository commit or release tag. Cite original datasets and review reports separately as listed in `provenance/SOURCE_RIGHTS.md`. The original SYNERGY tables retain CC0-1.0. Source-specific terms remain in force; no blanket license is assigned to mixed-source data. A software license (MIT is proposed for original REVIEW-X code only) requires author/copyright-holder confirmation. See `LICENSE_STATUS.md`.
