import unittest
from collections import Counter

from run_study import estimate, init_db, seed_data


class CohortTest(unittest.TestCase):
    def setUp(self):
        self.db = init_db()
        self.addCleanup(self.db.close)

    def case(self, pid, age=45, capture="2025-01-31", death=None):
        self.db.execute("INSERT INTO patients VALUES (?,?,0,0,?)", (pid, age, death))
        self.db.execute("INSERT INTO discharges VALUES (?,?,'2025-01-01',?)", (pid, pid, capture))

    def event(self, pid, date, kind):
        self.db.execute("INSERT INTO events(patient_id,event_date,kind) VALUES (?,?,?)", (pid, date, kind))

    def get_flags(self, pid):
        row = self.db.execute("SELECT followup,readmission,death_in_window FROM cohort WHERE patient_id=?", (pid,)).fetchone()
        return tuple(row)

    def test_inclusive_windows(self):
        for pid in range(1, 5):
            self.case(pid)
        for pid, stamp in enumerate(["2025-01-08", "2025-01-09", "2025-01-01", "2025-01-02"], 1):
            self.event(pid, stamp, "outpatient_completed")
        for pid, stamp in enumerate(["2025-01-09", "2025-01-31", "2025-02-01", "2025-01-01"], 1):
            self.event(pid, stamp, "inpatient_unplanned")
        self.assertEqual([self.get_flags(pid) for pid in range(1, 5)], [
            (1, 1, 0), (0, 1, 0), (0, 0, 0), (1, 0, 0)
        ])

    def test_planned_scheduled_and_death(self):
        self.case(1, death="2025-01-11")
        self.case(2, death="2025-01-11")
        self.event(1, "2025-01-03", "outpatient_scheduled")
        self.event(1, "2025-01-04", "inpatient_planned")
        self.event(1, "2025-01-10", "inpatient_planned")
        self.event(1, "2025-01-11", "inpatient_unplanned")
        self.event(2, "2025-01-10", "inpatient_unplanned")
        self.assertEqual(self.get_flags(1), (0, 0, 1))
        self.assertEqual(self.get_flags(2), (0, 1, 1))

    def test_exclusions_and_first_index(self):
        self.case(1, age=17, capture="2025-01-20")
        self.case(2, age=18, capture="2025-01-20")
        self.case(3, death="2025-01-08")
        self.case(4)
        self.event(4, "2025-01-08", "inpatient_unplanned")
        self.db.execute("INSERT INTO discharges VALUES (5,4,'2025-02-01','2025-04-01')")
        screened = dict(self.db.execute("SELECT patient_id,eligibility FROM screened"))
        self.assertEqual(screened, {
            1: "under_18", 2: "insufficient_capture", 3: "death_by_landmark", 4: "early_readmission"
        })
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM cohort").fetchone()[0], 0)

    def test_synthetic_flow_reconciles(self):
        seed_data(self.db, 1000, 42)
        counts = Counter(r[0] for r in self.db.execute("SELECT eligibility FROM screened"))
        count, unique = self.db.execute("SELECT COUNT(*), COUNT(DISTINCT patient_id) FROM cohort").fetchone()
        self.assertEqual(count, unique)
        self.assertEqual(count, counts["eligible"])
        self.assertEqual(sum(counts.values()), 1000)


class AnalysisTest(unittest.TestCase):
    def test_standardization_changes_crude_difference(self):
        cells = {0: [[80, 8], [20, 2]], 1: [[20, 8], [80, 32]]}
        _, _, crude, adjusted = estimate(cells)
        self.assertAlmostEqual(crude[1] - crude[0], .18)
        self.assertEqual(adjusted, [.25, .25])

    def test_nonoverlap_stops_estimation(self):
        with self.assertRaisesRegex(ValueError, "overlap"):
            estimate({0: [[1, 0], [0, 0]], 1: [[1, 0], [1, 0]]})
