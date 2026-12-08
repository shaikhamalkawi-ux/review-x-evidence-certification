# REVIEW-X — source-projection verification companion

**Scientific baseline: R56 — Compact Robust Comparator (unchanged).**

This companion verifies the source-to-register link for the two resource-disclosure case studies, not independent human interpretation or the accuracy of original experiments. The script reads source files obtained separately by the reviewer; it emits aggregate counts and cryptographic fingerprints, not source rows or full-text form responses. No new experiment, parameter, result table, or paper version is introduced.

## Obtain the exact source vintages

- Lobanov, Körner, Pate, Lio and Joyce (2026), PFAL data and code: [Zenodo version record 23452909](https://zenodo.org/records/23452909), `PFAL_meta_analysis_dataset.xlsx`. The record labels this deposit v6; its exact accompanying README labels the internal package 1.4.0. The workbook's SHA-256 is recorded in the script and matches the publisher's archived SHA256SUMS.txt. Compiled data and documentation are CC BY 4.0, with attribution; third-party publications retain their rights. See the original deposit LICENSES.txt.
- Md Saeed Siddik (2025), Jupyter literature review: [Zenodo version record 15226809](https://zenodo.org/records/15226809), `data_extraction_forms.zip` (v1). Do not substitute v2 (record 17377280). V1 redistribution terms were not resolved by the current retrieved record; the source forms and extracted response text are not redistributed in this companion.

## Run the check

With Python 3 and openpyxl 3.x installed:

```
python -m pip install 'openpyxl>=3,<4'
python verify_source_projection.py --sources ./original_files --out result.json
```

Optional for authorized reviewers with the separately supplied private replay:

```
python verify_source_projection.py --sources ./original_files --register-root ./r55/inputs --out result.json
```

The second command also checks the codes, source locators, and withdrawal blocks against every frozen reference row; Jupyter's normalized literal responses are checked as well. A digest mismatch stops the audit. The output does not establish an extraction scheme for different source vintages or independent semantic coding accuracy.

Expected totals: PFAL 689 eligible rows in 125 blocks; 36 energy flags and 6 water flags. Jupyter 146 forms in 146 blocks; 34 exact yes, 96 exact no, and 16 unresolved collaboration codes; 60 literal developed-solution and 26 literal tool labels. All 1,816 code comparisons, 835 locator comparisons, 835 block comparisons and 438 literal-response comparisons pass against the frozen private registers. The unchanged R56 rational certificate verifier was separately rerun and matches its frozen 12-certificate QA record. It requires the private companion inputs, which are not included here.

Project code is made available for research review under the existing repository license status. No new blanket code or data license is asserted. No user trial, human coding validation, or global historical replay is claimed.
