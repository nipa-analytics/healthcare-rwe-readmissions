# Post-Discharge Follow-Up and 30-Day Readmissions

A synthetic real-world evidence **methods** pipeline for a day-7 landmark cohort. It asks whether completed outpatient follow-up in the first week is associated with unplanned readmission on days 8–30 among adults alive and free of unplanned readmission at day 7.

Run from the extracted project folder with Python 3.10+ (SQLite 3.25+). No packages, patient data, or API keys are required.

```bash
python run_study.py
python -m unittest discover -s tests -v
```

Windows: use `py` in place of `python` if needed. To repeat the bundled results, use defaults (3,000 patients, seed 42, 1,000 bootstrap resamples). To experiment, use `python run_study.py --size 4000 --seed 123 --out trial`. The program stops rather than silently extrapolating when exposure groups do not overlap in an observed stratum.

| File | Purpose |
|---|---|
| [study_protocol.md](study_protocol.md) | Study question, eligibility, date windows, estimand, limitations |
| [data_dictionary.md](data_dictionary.md) | Input and derived field definitions |
| [sql/01_build_cohort.sql](sql/01_build_cohort.sql) | Index selection, exclusions, exposure and outcome |
| [outputs/study_report.md](outputs/study_report.md) | Bundled report with cohort flow, crude and adjusted risks and intervals |
| [outputs/cohort_flow.csv](outputs/cohort_flow.csv) | Machine-readable exclusion counts |
| [outputs/metrics.json](outputs/metrics.json) | Machine-readable estimates and diagnostics |

The synthetic generator intentionally gives higher-risk groups more follow-up and encodes a lower readmission probability with follow-up. This demonstrates how adjustment can change an observed association. It is **not** a real-world finding, a clinical validation, or evidence that follow-up prevents readmissions.
