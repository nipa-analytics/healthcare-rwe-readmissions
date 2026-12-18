# Data dictionary

All rows are generated at runtime. No patient data or external files are needed. Dates are ISO calendar dates (YYYY-MM-DD), with no time-of-day or time zone.

| Table | Fields | Definition |
|---|---|---|
| patients | patient_id, age, comorbidity_group, prior_use_group, death_date | One row per synthetic patient; age and binary groups are baseline values at index discharge. Groups 0 and 1 indicate lower and higher burden/use, respectively; age is in years. Null death date means no death recorded in the simulation. |
| discharges | discharge_id, patient_id, discharge_date, capture_through | Discharge identifier and date; capture_through is the inclusive end of source capture, independent of death. |
| events | event_id, patient_id, event_date, kind | Dated completed or scheduled outpatient visit, or unplanned or planned inpatient admission. |
| screened | index discharge fields, baseline fields, day7, day30, eligibility | One first discharge per person and mutually exclusive screening decision. |
| cohort | patient_id, discharge_id, discharge_date, age, age_65_plus, comorbidity_group, prior_use_group, followup, readmission, death_in_window | Eligible cohort; binary flags are 0/1. Exposure is completed follow-up on days 1–7; outcome is unplanned admission on days 8–30 before death. |

The included schema and simulator are designed for controlled data. External data would need validation of dates, identifiers, temporal consistency, event semantics, and baseline covariates before ingestion.
