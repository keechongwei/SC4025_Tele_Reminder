import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import reminder  # noqa: E402


def task(name, start, end, owners=("Jacob",), note=None):
    t = {"area": "Test", "task": name, "owners": list(owners),
         "start": date.fromisoformat(start), "end": date.fromisoformat(end)}
    if note:
        t["note"] = note
    return t


MONDAY = date(2026, 11, 9)  # window: passed 2-8 Nov, this week 9-15 Nov


class ClassifyTests(unittest.TestCase):
    def section_of(self, t):
        sections = reminder.classify([t], MONDAY)
        found = [k for k, v in sections.items() if t in v]
        return found[0] if found else None

    def test_passed_includes_last_seven_days_only(self):
        self.assertEqual(self.section_of(task("a", "2026-11-01", "2026-11-08")), "passed")
        self.assertEqual(self.section_of(task("b", "2026-10-30", "2026-11-02")), "passed")
        self.assertIsNone(self.section_of(task("c", "2026-10-25", "2026-11-01")))

    def test_due_covers_today_to_sixth_day(self):
        self.assertEqual(self.section_of(task("a", "2026-11-09", "2026-11-09")), "due")
        self.assertEqual(self.section_of(task("b", "2026-11-01", "2026-11-15")), "due")
        self.assertNotEqual(self.section_of(task("c", "2026-11-10", "2026-11-16")), "due")

    def test_starting_this_week_but_due_later(self):
        self.assertEqual(self.section_of(task("a", "2026-11-12", "2026-11-20")), "starting")

    def test_in_progress_started_before_and_due_after_window(self):
        self.assertEqual(self.section_of(task("a", "2026-11-01", "2026-11-20")), "in_progress")

    def test_far_future_and_old_tasks_are_left_out(self):
        self.assertIsNone(self.section_of(task("a", "2026-11-17", "2026-11-20")))
        self.assertIsNone(self.section_of(task("b", "2026-10-01", "2026-10-05")))


class MessageTests(unittest.TestCase):
    def test_owner_names(self):
        self.assertEqual(reminder.owners_text(task("a", "2026-11-09", "2026-11-09", owners=["Everyone"])), "Everyone")
        self.assertEqual(reminder.owners_text(task("c", "2026-11-09", "2026-11-09", owners=["Harsh", "Hansen"])), "Harsh, Hansen")

    def test_note_follows_the_date(self):
        t = task("Record", "2026-11-14", "2026-11-14", owners=["Everyone"], note="Backup day: Sun 15 Nov")
        text = reminder.format_message(reminder.classify([t], MONDAY), MONDAY)
        self.assertIn("• Record: Everyone (due Sat 14 Nov; Backup day: Sun 15 Nov)", text)

    def test_empty_week_says_so(self):
        text = reminder.format_message(reminder.classify([], MONDAY), MONDAY)
        self.assertIn("Nothing due, starting or passed this week.", text)

    def test_real_task_file_loads(self):
        tasks = reminder.load_tasks()
        self.assertEqual(len(tasks), 28)
        self.assertTrue(all(t["start"] <= t["end"] for t in tasks))


if __name__ == "__main__":
    unittest.main()
