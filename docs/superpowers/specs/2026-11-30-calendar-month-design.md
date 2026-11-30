# Bar calendar tab: readable month grid

Status: approved by the owner on 2026-11-30.

## Intent
In the control centre's Calendar tab (`bar/modules/controls/CalendarWide.qml`) the event pills cover the day
numbers, titles are cut to the same unreadable prefix, every event has one colour, and the clock leaves the
agenda too little room. The owner wants it uncluttered and pleasant to look at.

Reproduced on a virtual output: a cell is about 61 units high; the number plus two pills needs about 68.

## Approaches
- A, dots only: cleanest, but titles are visible only after clicking a day.
- B, one class label plus dots: classes readable at a glance, nothing overlaps. **Picked by the owner.**
- C, taller panel with the current pills: familiar, but titles stay cut.

## Design
Categories, decided from the event alone, first match wins:
1. Holiday: calendar named `Feriados`, or a title in `[square brackets]`.
2. Payment: title starting with a card or car emoji or the word `Pagar`, or containing `€`.
3. Class: any other timed event.
4. Other: any other all-day event.

Day cell: number top left; up to 3 dots top right for payments and other events; one label along the bottom.
The label is a day off (bracketed title) if there is one, otherwise the first class, otherwise a named holiday;
a named day without brackets never hides a class, and names a day off when both are there. A class titled
`UC…` / `UFCD …` shows only its code and goes before other classes; repeats are merged; `+n` counts the
classes not shown.
The number and the label never overlap.

Colours come from the theme: classes primary, payments warning, holidays success, other dimmed text.

Agenda: the clock and long date go (the bar shows them). Classes and holidays keep the current cards;
payments and other events become one-line rows. Each has its category colour.

Height: the tab asks for at least 540 units, as the calculator tab does with 500.

## Non-goals
The clock popout (`CalendarView.qml`), the island's calendar, the Calendar service and event editing.

## Done when
Screenshots of a busy month show no overlap, and the shell log has no new warnings (the current
`Cannot read property 'width' of null` from the event pills goes too).
