PRAGMA foreign_keys = ON;

CREATE TABLE patients (
    patient_id INTEGER PRIMARY KEY,
    age INTEGER NOT NULL CHECK (age BETWEEN 0 AND 120),
    comorbidity_group INTEGER NOT NULL CHECK (comorbidity_group IN (0,1)),
    prior_use_group INTEGER NOT NULL CHECK (prior_use_group IN (0,1)),
    death_date TEXT
);
CREATE TABLE discharges (
    discharge_id INTEGER PRIMARY KEY,
    patient_id INTEGER NOT NULL REFERENCES patients,
    discharge_date TEXT NOT NULL,
    capture_through TEXT NOT NULL
);
CREATE TABLE events (
    event_id INTEGER PRIMARY KEY,
    patient_id INTEGER NOT NULL REFERENCES patients,
    event_date TEXT NOT NULL,
    kind TEXT NOT NULL CHECK (kind IN (
        'outpatient_completed', 'outpatient_scheduled', 'inpatient_unplanned', 'inpatient_planned'
    ))
);
CREATE INDEX events_lookup ON events(patient_id, kind, event_date);
