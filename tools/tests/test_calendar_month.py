"""bar/modules/controls/CalendarWide.qml: what a day of the month grid shows, run in Node from the QML source."""
import json
import shutil
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import qml_js  # noqa: E402

SRC = (Path(__file__).resolve().parents[2] / "Configs/.config/quickshell/bar/modules/controls/CalendarWide.qml").read_text()


def ev(title, all_day=False, calendar="Main"):
    return {"title": title, "allDay": all_day, "calendar": calendar}


def call(name, *args):
    prelude = "\n".join(qml_js.extract_function(SRC, f) for f in ("category", "shortTitle", "daySummary"))
    return qml_js.run_node(f"{prelude}\nconsole.log(JSON.stringify({name}(...{json.dumps(args)})));")


@unittest.skipUnless(shutil.which("node"), "node not installed")
class Category(unittest.TestCase):
    def test_holiday_by_calendar_or_brackets(self):
        self.assertEqual(call("category", ev("Named Day", True, "Feriados")), "holiday")
        self.assertEqual(call("category", ev("[DAY OFF]")), "holiday")

    def test_payment_by_emoji_verb_or_euro(self):
        for title in ("\U0001F4B3 Phone", "\U0001F697 Car insurance", "Pagar phone", "Loan 30,00 €"):
            self.assertEqual(call("category", ev(title)), "payment", title)

    def test_timed_is_class_and_all_day_is_other(self):
        self.assertEqual(call("category", ev("Workshop")), "class")
        self.assertEqual(call("category", ev("Deadline", True)), "other")

    def test_missing_fields(self):
        self.assertEqual(call("category", {"allDay": True}), "other")
        self.assertEqual(call("shortTitle", {}), "")


@unittest.skipUnless(shutil.which("node"), "node not installed")
class DaySummary(unittest.TestCase):
    def test_code_only_repeats_merged_further_classes_counted(self):
        day = [ev("Workshop"), ev("UC00001 - First"), ev("UC00001 - First"), ev("UFCD 1234 - Second")]
        self.assertEqual(call("daySummary", day), {"label": "UC00001", "kind": "class", "extra": 2, "dots": []})

    def test_day_off_wins_takes_the_name_and_counts_classes(self):
        day = [ev("UC00001 - First"), ev("[DAY OFF]"), ev("Named Day", True, "Feriados")]
        self.assertEqual(call("daySummary", day), {"label": "Named Day", "kind": "holiday", "extra": 1, "dots": []})
        self.assertEqual(call("daySummary", [ev("[DAY OFF]")])["label"], "DAY OFF")

    def test_named_day_never_hides_a_class(self):
        day = [ev("Named Day", True, "Feriados"), ev("UC00001 - First")]
        self.assertEqual(call("daySummary", day), {"label": "UC00001", "kind": "class", "extra": 0, "dots": []})
        self.assertEqual(call("daySummary", day[:1])["kind"], "holiday")

    def test_at_most_three_dots_payments_first(self):
        day = [ev("Deadline", True)] + [ev(f"Bill {i} €", True) for i in range(3)]
        self.assertEqual(call("daySummary", day), {"label": "", "kind": "", "extra": 0, "dots": ["payment"] * 3})
        self.assertEqual(call("daySummary", day[:2])["dots"], ["payment", "other"])

    def test_empty_day(self):
        self.assertEqual(call("daySummary", []), {"label": "", "kind": "", "extra": 0, "dots": []})


if __name__ == "__main__":
    unittest.main()
