# Reproducibility and supplementary material

The main manuscript retains the formal conditions, scientific arguments, result tables and limitations. The journal supplement should retain essential proof details, source definitions and result interpretation. Move only duplicate machine-readable traces, detailed test logs, executable templates, per-case certificates and extended diagnostics to a stable, versioned online repository **after** public access and checksum/commit verification. Do not remove any material needed to evaluate the mathematical claims merely to reduce length. The R42 journal-adaptation candidate condenses the presentation while retaining formal derivations and results not in the public snapshot. It points to the pinned SYNERGY mask summaries, the publishing-margin bounds and endpoint witnesses, and the archived gap map, test scripts and logs. The full R41 supplement and historical reconstruction remain privately preserved.

## Executable scope

`verify_public.py` checks the current public payload against its manifest. `tests/run_selected_replay.py` checks selected public worked cases in a fresh temporary directory. Source rights are separated by component. Source links and the exact CC0 label hashes are retained in `provenance/SOURCE_RIGHTS.md` and `cases/synergy/results/source_manifest.csv`; the older historical source ledger is retained privately. The public tree does not include the 218-file historical code archive or the full private historical replay.

The R26 historical archive identity checker expects the original historical R25 package, which was not recovered. Do not substitute reconstructed archives under old identities. R40R2 selected historical computations were reconstructed and verified in three separate private checkpoints, with a combined run exceeding the execution limit; these separate private checkpoints are historical code preservation, not a claim that all historical tests were rerun in this release.

Optional browser conformance: install `playwright` and run the browser installer or supply a local Chromium executable. The historical R18 test uses `/usr/bin/chromium`. For other browsers, test compatibility separately. No network dependencies in the application itself. The original R18 artifact is a single HTML file; the guided interface uses four local scripts. A certificate includes the register, not an attestation of source truth. Audit private files offline; only share exported certificates after rights and confidentiality review.

## Workspace 2.0 interface update

The original R18 HTML, JavaScript engine, Python checker, stored certificates, source data and scientific calculations are unchanged. `tests/test_workspace.py` validates the custom row builder, stale-output safeguards, task/report exports, the aggregate page against all 42 archived R41 bounds and both R40 endpoint witnesses, and enumerated marginal families. Run with Playwright and Chromium. Local UI tests inline the exact script assets rather than claiming live deployment verification. Aggregate JSON has schema `review-x/aggregate-audit/1`, separate from the R18 count certificate. The user-declared inputs are not independently source-verified.

## R46 separate simulation checkpoint

See `cases/dynamic_verification/README.md` for exact input hash, protocol, scripts and stored summaries. `tests/test_simulation_lab.py` checks the new HTML teaching scheduler against Python on 48 fixed synthetic instances and compares every factorial cell to archived outputs; no change to portable evidence certificate schema or scientific snapshot.
