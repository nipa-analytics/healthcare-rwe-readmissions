"""Synthetic landmark cohort demo; Python standard library only."""

import argparse
import csv
import json
import random
import sqlite3
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EXCLUSIONS = ("under_18", "insufficient_capture", "death_by_landmark", "early_readmission")


def init_db():
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    for script in ("00_schema.sql", "01_build_cohort.sql"):
        db.executescript((ROOT / "sql" / script).read_text(encoding="utf-8"))
    return db


def seed_data(db, size, seed):
    rng = random.Random(seed)
    for pid in range(1, size + 1):
        start = date(2025, 1, 1) + timedelta(days=rng.randrange(90))

        def day(n):
            return (start + timedelta(days=n)).isoformat()

        age = rng.randint(16, 89)
        older = int(age >= 65)
        comorbidity = int(rng.random() < .28 + .24 * older)
        prior_use = int(rng.random() < .20 + .23 * comorbidity)
        draw = rng.random()
        death = day(rng.randint(1, 7)) if draw < .012 else (
            day(rng.randint(8, 30)) if draw < .045 else None
        )
        db.execute("INSERT INTO patients VALUES (?,?,?,?,?)", (pid, age, comorbidity, prior_use, death))
        capture = day(20 if rng.random() < .035 else 45)
        db.execute("INSERT INTO discharges VALUES (?,?,?,?)", (pid, pid, day(0), capture))

        def event(n, kind):
            stamp = day(n)
            if stamp <= capture and (death is None or stamp < death):
                db.execute("INSERT INTO events(patient_id,event_date,kind) VALUES (?,?,?)",
                           (pid, stamp, kind))

        followup = int(rng.random() < .28 + .12 * older + .20 * comorbidity + .18 * prior_use)
        if followup:
            event(rng.randint(1, 7), "outpatient_completed")
        elif rng.random() < .4:
            event(rng.randint(1, 7), "outpatient_scheduled")
        if rng.random() < .035 + .04 * prior_use:
            event(rng.randint(1, 7), "inpatient_unplanned")
        if rng.random() < .08 + .08 * older + .10 * comorbidity + .12 * prior_use - .06 * followup:
            event(rng.randint(8, 30), "inpatient_unplanned")
        if rng.random() < .10:
            event(rng.randint(8, 30), "inpatient_planned")
    db.commit()


def summarize(rows):
    # Per stratum and exposure, store [sample count, readmission count].
    cells = defaultdict(lambda: [[0, 0], [0, 0]])
    for row in rows:
        key = (row["age_65_plus"], row["comorbidity_group"], row["prior_use_group"])
        cell = cells[key][row["followup"]]
        cell[0] += 1
        cell[1] += row["readmission"]
    return cells


def estimate(cells):
    n = [sum(cell[a][0] for cell in cells.values()) for a in (0, 1)]
    events = [sum(cell[a][1] for cell in cells.values()) for a in (0, 1)]
    if not all(n):
        raise ValueError("Both exposure groups must be present.")
    crude = [events[a] / n[a] for a in (0, 1)]
    if any(not cell[0][0] or not cell[1][0] for cell in cells.values()):
        raise ValueError("No exposure overlap in at least one observed stratum; no adjusted estimate.")
    adjusted = [
        sum((cell[0][0] + cell[1][0]) / sum(n) * (cell[a][1] / cell[a][0])
            for cell in cells.values()) for a in (0, 1)
    ]
    return n, events, crude, adjusted


def analyze(rows, replicates, seed):
    cells = summarize(rows)
    n, events, crude, adjusted = estimate(cells)
    rng = random.Random(seed)
    draws = [[], []]
    rejected = 0
    for _ in range(replicates):
        try:
            _, _, c, a = estimate(summarize(rng.choices(rows, k=len(rows))))
        except ValueError:
            rejected += 1
            continue
        draws[0].append(c[1] - c[0])
        draws[1].append(a[1] - a[0])
    if rejected / replicates > .05 or not draws[0]:
        raise ValueError("Too many non-estimable bootstrap resamples; examine overlap.")

    def interval(values):
        values.sort()
        def quantile(p):
            j = (len(values) - 1) * p
            low = int(j)
            return values[low] + (j - low) * (values[min(low + 1, len(values) - 1)] - values[low])
        return [quantile(.025), quantile(.975)]

    return {
        "groups": [
            {"followup": a, "n": n[a], "readmissions": events[a], "crude_risk": crude[a],
             "adjusted_risk": adjusted[a], "deaths_in_window": sum(
                 r["death_in_window"] for r in rows if r["followup"] == a)}
            for a in (0, 1)
        ],
        "crude_difference": crude[1] - crude[0],
        "adjusted_difference": adjusted[1] - adjusted[0],
        "crude_ci95": interval(draws[0]),
        "adjusted_ci95": interval(draws[1]),
        "strata": len(cells),
        "minimum_cell_size": min(arm[0] for cell in cells.values() for arm in cell),
        "bootstrap_replicates": replicates,
        "bootstrap_rejected": rejected,
    }


def render_report(flow, result):
    def pct(x):
        return f"{100*x:.2f}%"

    def contrast(key):
        low, high = result[f"{key}_ci95"]
        return f"{100*result[f'{key}_difference']:+.2f} pp (95% bootstrap CI {100*low:+.2f} to {100*high:+.2f} pp)"

    lines = [
        "# Synthetic study report", "",
        "**Simulated data only. This is a methods demonstration, not real-world evidence or a causal estimate.**",
        "", "## Cohort flow", "", "| Step | Excluded | Remaining |", "|---|---:|---:|",
    ]
    lines += [f"| {label} | {excluded} | {remaining} |" for label, excluded, remaining in flow]
    lines += [
        "", "## Days 8–30 unplanned readmission", "",
        "| Follow-up on days 1–7 | Patients | Readmissions | Crude risk | Adjusted risk | Deaths on days 8–30* |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for g in result["groups"]:
        label = "Completed follow-up" if g["followup"] else "No completed follow-up"
        lines.append(f"| {label} | {g['n']} | {g['readmissions']} | {pct(g['crude_risk'])} | "
                     f"{pct(g['adjusted_risk'])} | {g['deaths_in_window']} |")
    lines += [
        "", "*Death counts can include people who were readmitted before death.*", "",
        "Differences are reported as completed minus no completed follow-up.", "",
        f"- Crude: {contrast('crude')}",
        f"- Adjusted: {contrast('adjusted')}",
        f"- Observed strata: {result['strata']}; smallest exposure-by-stratum cell: {result['minimum_cell_size']}.",
        f"- Bootstrap: {result['bootstrap_replicates']} resamples; {result['bootstrap_rejected']} omitted for lack of overlap.",
        "", "The generator deliberately makes follow-up more common in higher-risk groups and encodes a lower target "
        "readmission probability with follow-up. These estimates reflect that simulation design. See the protocol "
        "for the estimand, competing events, and limitations.", "",
    ]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", type=int, default=3000)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--bootstrap", type=int, default=1000)
    parser.add_argument("--out", type=Path, default=ROOT / "outputs")
    args = parser.parse_args()
    if args.size < 1 or args.bootstrap < 100:
        parser.error("Use a positive size and at least 100 bootstrap resamples.")
    with init_db() as db:
        seed_data(db, args.size, args.seed)
        counts = Counter(r[0] for r in db.execute("SELECT eligibility FROM screened"))
        rows = list(db.execute("SELECT * FROM cohort ORDER BY patient_id"))
    remaining = sum(counts.values())
    flow = [("Unique index discharges", 0, remaining)]
    for reason in EXCLUSIONS:
        remaining -= counts[reason]
        flow.append((reason.replace("_", " ").capitalize(), counts[reason], remaining))
    assert remaining == len(rows)
    try:
        result = analyze(rows, args.bootstrap, args.seed + 1)
    except ValueError as exc:
        parser.exit(2, f"Cannot estimate study results: {exc}\n")
    result.update({"synthetic_only": True, "generator_seed": args.seed, "generated_patients": args.size})
    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out / "cohort_flow.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(("step", "excluded", "remaining"))
        writer.writerows(flow)
    (args.out / "metrics.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    (args.out / "study_report.md").write_text(render_report(flow, result), encoding="utf-8")
    print(f"Analyzed {len(rows)} of {args.size} synthetic patients. Results: {args.out}")


if __name__ == "__main__":
    main()
