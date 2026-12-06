# External inputs for exact historical replay

The supplied code is deliberately source-hash-locked. Obtain the original materials from the lawful source and place them here using the exact names. Do not bypass the checks if the public server returns different bytes or a new version.

- `CL2-17-e1152-s009.xlsx`: Dietrichson et al., [10.1002/cl2.1152](https://doi.org/10.1002/cl2.1152), Appendix H, [article](https://pmc.ncbi.nlm.nih.gov/articles/PMC8356298/), [source-linked appendix](https://pmc.ncbi.nlm.nih.gov/articles/instance/8356298/bin/CL2-17-e1152-s009.xlsx). Frozen user-supplied file 431826 bytes, SHA-256 `0434c8919556da27ef2af7f97a3b29d3014ceb27fde05ec090b357f2b450714e`; source-linked identity/schema confirmed, not independent publisher-byte parity.
- `ED_review.html`: frozen article HTML, 1233079 bytes, SHA-256 `6911517ca89c4f42d25b243d12dd946182cb7125358cedba59a0bf0f2239e782`. HTML servers may change serialization; exact historical bytes may not be available from a new request.

After matching both files: `python cases/context/code/audit.py --out context_results`; then `python cases/context/analysis/joint_disclosure.py --r40 cases/context --out joint_results`. The public tree does not claim an independently executable full context replay without those inputs. Aggregate results in this directory were generated from the private, verified source snapshots; no claim of exact selected-analysis or intervention-level membership.
