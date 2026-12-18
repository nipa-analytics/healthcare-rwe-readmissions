# Synthetic study report

**Simulated data only. This is a methods demonstration, not real-world evidence or a causal estimate.**

## Cohort flow

| Step | Excluded | Remaining |
|---|---:|---:|
| Unique index discharges | 0 | 3000 |
| Under 18 | 65 | 2935 |
| Insufficient capture | 111 | 2824 |
| Death by landmark | 24 | 2800 |
| Early readmission | 141 | 2659 |

## Days 8–30 unplanned readmission

| Follow-up on days 1–7 | Patients | Readmissions | Crude risk | Adjusted risk | Deaths on days 8–30* |
|---|---:|---:|---:|---:|---:|
| No completed follow-up | 1486 | 231 | 15.55% | 18.18% | 47 |
| Completed follow-up | 1173 | 171 | 14.58% | 11.24% | 38 |

*Death counts can include people who were readmitted before death.*

Differences are reported as completed minus no completed follow-up.

- Crude: -0.97 pp (95% bootstrap CI -3.75 to +1.84 pp)
- Adjusted: -6.94 pp (95% bootstrap CI -9.61 to -4.33 pp)
- Observed strata: 8; smallest exposure-by-stratum cell: 40.
- Bootstrap: 1000 resamples; 0 omitted for lack of overlap.

The generator deliberately makes follow-up more common in higher-risk groups and encodes a lower target readmission probability with follow-up. These estimates reflect that simulation design. See the protocol for the estimand, competing events, and limitations.
