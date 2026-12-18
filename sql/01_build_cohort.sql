CREATE VIEW screened AS
WITH ranked AS (
    SELECT d.*, ROW_NUMBER() OVER (
        PARTITION BY patient_id ORDER BY discharge_date, discharge_id
    ) AS rn
    FROM discharges AS d
),
index_dates AS (
    SELECT r.*, p.age, p.comorbidity_group, p.prior_use_group, p.death_date,
        date(discharge_date, '+7 days') AS day7,
        date(discharge_date, '+30 days') AS day30
    FROM ranked AS r JOIN patients AS p USING (patient_id)
    WHERE rn = 1
)
SELECT i.*,
    CASE
        WHEN age < 18 THEN 'under_18'
        WHEN capture_through < day30 THEN 'insufficient_capture'
        WHEN death_date <= day7 THEN 'death_by_landmark'
        WHEN EXISTS (
            SELECT 1 FROM events AS e
            WHERE e.patient_id = i.patient_id AND kind = 'inpatient_unplanned'
              AND event_date > i.discharge_date AND event_date <= i.day7
        ) THEN 'early_readmission'
        ELSE 'eligible'
    END AS eligibility
FROM index_dates AS i;

CREATE VIEW cohort AS
SELECT patient_id, discharge_id, discharge_date, age,
    CAST(age >= 65 AS INTEGER) AS age_65_plus, comorbidity_group, prior_use_group,
    EXISTS (
        SELECT 1 FROM events AS e
        WHERE e.patient_id = s.patient_id AND kind = 'outpatient_completed'
          AND event_date > s.discharge_date AND event_date <= s.day7
    ) AS followup,
    EXISTS (
        SELECT 1 FROM events AS e
        WHERE e.patient_id = s.patient_id AND kind = 'inpatient_unplanned'
          AND event_date > s.day7 AND event_date <= s.day30
          AND (s.death_date IS NULL OR event_date < s.death_date)
    ) AS readmission,
    EXISTS (
        SELECT 1 WHERE s.death_date > s.day7 AND s.death_date <= s.day30
    ) AS death_in_window
FROM screened AS s
WHERE eligibility = 'eligible';
