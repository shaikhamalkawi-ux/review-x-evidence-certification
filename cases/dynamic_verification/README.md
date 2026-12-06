# R46 dynamic verification checkpoint (exploratory)
This follow-up is separate from the R44 manuscript and the R18 scientific certificate engine. It explores assumed scheduling resources, not actual review time, costs, coding validity, or source completeness. The exact derived PFAL/Jupyter input already resides at `portable/examples/archived_gap_map.csv` (SHA-256 a9db7dfa8ab257c03e300b2c6a7d936d8962bb373f34f13ceee7364f319dd6cc). No new third-party source material is redistributed. See `provenance/SOURCE_RIGHTS.md` and PROTOCOL.md.

To reproduce in a new directory (do not write into the checksum-locked public tree):

```sh
mkdir -p /tmp/reviewx-r46-replay/inputs /tmp/reviewx-r46-replay/results
cp cases/dynamic_verification/*.py /tmp/reviewx-r46-replay/
cp portable/examples/archived_gap_map.csv /tmp/reviewx-r46-replay/inputs/
cd /tmp/reviewx-r46-replay
python -B simulate.py
python -B verify_tick.py
python -B verify_optimum.py
```
The first two use the Python standard library. The last uses NumPy and SciPy MILP/HiGHS (tested Python 3.13.5, SciPy 1.17.0, NumPy 2.3.5); compare all generated CSVs and QA summaries to this version's included summaries. Full per-run and replicate-0 event traces are generated instead of duplicated here. Optimization witnesses can differ across solver versions; the exact objective is independently enumerated. No OR-Tools, MATLAB, SimPy or Colab execution claimed.

Coverage/duration beats sound shortest in 637/1152 paired scenarios, ties 433 and loses 82 (mean +2.498 determinate claims). Against closure-pressure/duration it wins 193, ties 584 and loses 375 (mean -0.592). Closure pressure beats shortest on total counts on average but has fewer determinate Jupyter claims (1.904 vs 2.702); PFAL and Jupyter are unequal overlapping claim families, and this is not a fairness or human-efficiency claim. These are synthetic scenario weights, not a population sample. All factor cells and losses are available in `results/cell_comparisons.csv`. A certificate determined under partial disclosure agrees with the full archived decision, conditional on the codes. Hindsight-optimal schedules for 48 tiny synthetic instances agree with exact enumeration; they know future availability and codes and are not online competitors. Use the HTML Simulation Lab for teaching and fixed scenario exploration. Its synthetic demonstration is not an R46 empirical result and its outputs are not portable R18 evidence certificates. Source and software terms remain those of the repository; no software license chosen on behalf of authors.
