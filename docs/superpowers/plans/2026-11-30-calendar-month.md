# Calendar Month Grid Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** The control centre's Calendar tab shows a month with nothing overlapping and events told apart by kind.

**Architecture:** Pure functions in `CalendarWide.qml` classify events and summarise a day (tested in Node with
`tools/tests/qml_js.py`); the delegates only draw that summary.

**Tech Stack:** QML (Quickshell), Python unittest, Node.

**Spec:** `docs/superpowers/specs/2026-11-30-calendar-month-design.md`

## Global Constraints
- English in the repository; no personal event titles, paths or names.
- Colours only from `Theme`: class `primary`, payment `warning`, holiday `success`, other `textDim`.
- Do not touch `CalendarView.qml`, the island calendar or `shared/services/Calendar.qml`.

## Review Focus
- Two holiday entries on one day (bracketed and named): one label, the name, no `+n`.
- A named day (not a day off) on a class day: the class stays visible.
- Event without `title` or `calendar`: classified, no TypeError.
- Many payments on one day: at most 3 dots.
- Long non-UC class title: elided inside the cell, `+n` still visible.

### Task 1: Classification and day summary
**Files:** Modify `Configs/.config/quickshell/bar/modules/controls/CalendarWide.qml`; create `tools/tests/test_calendar_month.py`.

**Produces:**
- `category(e) -> "holiday"|"payment"|"class"|"other"` (spec order).
- `shortTitle(e) -> string`: UC/UFCD code, else title without surrounding brackets.
- `daySummary(events) -> {label, kind: "holiday"|"class"|"", extra: int, dots: ["payment"|"other", ...]}`
  with payments first, at most 3 dots.

- [ ] Write the tests for the rules above and the Review Focus data cases.
- [ ] `python3 -I tools/tests/test_calendar_month.py` fails (functions missing).
- [ ] Implement the three functions.
- [ ] The test passes. Commit.

### Task 2: Grid, agenda and height
**Files:** Modify `CalendarWide.qml`, `bar/modules/controlcenter/ControlCenter.qml` (`tabMinHeight`: calc 500, calendar 540).

**Consumes:** Task 1.

- [ ] Cell: number top left, dots top right, one label chip (3-unit colour bar, tint, `+n` never elided) at the bottom.
- [ ] Agenda: no clock; holidays and classes as cards, then payments and others as compact rows, coloured by kind.
- [ ] `tools/check.sh` and `tools/qml-lint.sh` pass.
- [ ] Screenshot on a headless output (busy month, 840 x 540 at 0.88): no overlap, no new log warnings. Commit.
