pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import Quickshell
import qs.bar.components
import qs.bar.services
import qs.shared.services

// The calendar filling a tab of the control centre: the month as a grid on the left (each day shows
// one label for its day off or classes, and dots for payments and other events) and the agenda of
// the selected day on the right. Arrows or the wheel change the month; a click on a day selects it.
// The small CalendarView stays for the bar's popout.
Item {
    id: root

    property int shift: 0
    property date selected: new Date()
    // Days off and classes first (the cards), then payments and the rest (one line each).
    readonly property var selectedEvents: {
        const order = ["holiday", "class", "payment", "other"];
        return Calendar.eventsOn(selected).slice().sort((a, b) => order.indexOf(category(a)) - order.indexOf(category(b)) || a.start - b.start);
    }
    readonly property date now: clock.date
    readonly property date month: new Date(now.getFullYear(), now.getMonth() + shift, 1)

    // The 6 weeks shown, starting on the Monday before the 1st.
    readonly property var days: {
        const start = new Date(month);
        start.setDate(1 - (month.getDay() + 6) % 7);
        return Array.from({
            length: 42
        }, (_, i) => new Date(start.getFullYear(), start.getMonth(), start.getDate() + i));
    }

    // What kind of event this is, from the event alone: the first rule that matches wins.
    function category(e) {
        const title = e.title || "";
        if (e.calendar === "Feriados" || /^\s*\[.*\]\s*$/.test(title))
            return "holiday";
        if (/^\s*(\u{1F4B3}|\u{1F697}|Pagar )/u.test(title) || title.includes("\u20ac"))
            return "payment";
        return e.allDay ? "other" : "class";
    }

    // The unit's code for "UC… - name" and "UFCD … - name", otherwise the title without [brackets].
    function shortTitle(e) {
        const title = (e.title || "").trim();
        const code = title.match(/^(UC\s?\d+|UFCD\s?\d+)/);
        return code ? code[1] : title.replace(/^\[(.*)\]$/, "$1");
    }

    // What a day of the grid shows. A day off (bracketed) beats the classes and takes the named
    // holiday's name if there is one; a named day on its own never hides a class.
    function daySummary(events) {
        const of = kind => events.filter(e => category(e) === kind);
        const holidays = of("holiday");
        const named = holidays.find(e => !/^\s*\[/.test(e.title || ""));
        const dayOff = holidays.some(e => /^\s*\[/.test(e.title || ""));
        const isCode = t => /^(UC|UFCD)\s?\d/.test(t);
        const classes = Array.from(new Set(of("class").map(e => shortTitle(e)))).sort((a, b) => isCode(b) - isCode(a));
        const dots = of("payment").map(() => "payment").concat(of("other").map(() => "other")).slice(0, 3);
        if (dayOff || (classes.length === 0 && holidays.length > 0))
            return {
                label: shortTitle(named || holidays[0]),
                kind: "holiday",
                extra: classes.length,
                dots: dots
            };
        return {
            label: classes[0] || "",
            kind: classes.length > 0 ? "class" : "",
            extra: Math.max(0, classes.length - 1),
            dots: dots
        };
    }

    function kindColor(kind) {
        return kind === "class" ? Theme.primary : kind === "payment" ? Theme.warning : kind === "holiday" ? Theme.success : Theme.textDim;
    }

    Component.onCompleted: Calendar.refresh()

    SystemClock {
        id: clock
        precision: SystemClock.Minutes
    }

    WheelHandler {
        onWheel: event => root.shift += event.angleDelta.y > 0 ? -1 : 1
    }

    RowLayout {
        anchors.fill: parent
        anchors.margins: 14
        spacing: 16

        // ── The month ─────────────────────────────────────────────────────────
        ColumnLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 8

            RowLayout {
                Layout.fillWidth: true

                StyledText {
                    Layout.fillWidth: true
                    text: Utils.formatDate(root.month, "MMMM yyyy")
                    font.pixelSize: Theme.titleLarge
                    font.weight: Font.DemiBold
                    font.capitalization: Font.Capitalize
                }

                IconButton {
                    visible: root.shift !== 0
                    size: 32
                    icon: "today"
                    onClicked: {
                        root.shift = 0;
                        root.selected = new Date();
                    }
                }
                IconButton {
                    size: 32
                    icon: "chevron_left"
                    onClicked: root.shift--
                }
                IconButton {
                    size: 32
                    icon: "chevron_right"
                    onClicked: root.shift++
                }
            }

            Row {
                Layout.fillWidth: true

                Repeater {
                    model: [1, 2, 3, 4, 5, 6, 0]

                    StyledText {
                        required property int modelData
                        width: grid.cellW
                        horizontalAlignment: Text.AlignHCenter
                        text: Utils.dayName(modelData, Locale.ShortFormat).slice(0, 3)
                        font.pixelSize: Theme.labelMedium
                        font.weight: Font.Bold
                        color: modelData === 0 || modelData === 6 ? Theme.tertiary : Theme.textDim
                    }
                }
            }

            Grid {
                id: grid
                Layout.fillWidth: true
                Layout.fillHeight: true
                columns: 7
                spacing: 0

                readonly property real cellW: width / 7
                readonly property real cellH: height / 6

                Repeater {
                    model: root.days

                    Item {
                        id: day

                        required property date modelData
                        readonly property bool inMonth: modelData.getMonth() === root.month.getMonth()
                        readonly property bool today: modelData.toDateString() === root.now.toDateString()
                        readonly property bool isSelected: modelData.toDateString() === root.selected.toDateString()
                        readonly property var summary: root.daySummary(Calendar.eventsOn(modelData))

                        width: grid.cellW
                        height: grid.cellH

                        Rectangle {
                            anchors.fill: parent
                            anchors.margins: 2
                            radius: Theme.shapeSmall
                            color: day.isSelected ? Theme.alpha(Theme.primary, 0.16) : day.today ? Theme.alpha(Theme.primary, 0.08) : Theme.alpha(Theme.text, day.inMonth ? 0.04 : 0.015)
                            border.width: day.isSelected ? 2 : day.today ? 1 : 0
                            border.color: Theme.primary
                        }

                        Rectangle {
                            id: number
                            x: 6
                            y: 5
                            width: 24
                            height: 24
                            radius: 12
                            color: day.today ? Theme.primary : "transparent"

                            StyledText {
                                anchors.centerIn: parent
                                text: day.modelData.getDate()
                                font.pixelSize: Theme.labelMedium
                                font.weight: day.today ? Font.Bold : Font.Normal
                                color: day.today ? Theme.onPrimary : day.inMonth ? Theme.text : Theme.textFaint
                            }
                        }

                        // Payments and other events: a dot each.
                        Row {
                            anchors.right: parent.right
                            anchors.rightMargin: 9
                            anchors.verticalCenter: number.verticalCenter
                            spacing: 3
                            opacity: day.inMonth ? 1 : 0.4

                            Repeater {
                                model: day.summary.dots

                                Rectangle {
                                    required property string modelData
                                    width: 6
                                    height: 6
                                    radius: 3
                                    color: root.kindColor(modelData)
                                }
                            }
                        }

                        // The day off or the first class, and how many classes more.
                        Rectangle {
                            visible: day.summary.label !== ""
                            anchors.left: parent.left
                            anchors.right: parent.right
                            anchors.bottom: parent.bottom
                            anchors.margins: 3
                            height: 18
                            radius: 5
                            color: Theme.alpha(root.kindColor(day.summary.kind), 0.18)
                            opacity: day.inMonth ? 1 : 0.4

                            Rectangle {
                                x: 2
                                anchors.verticalCenter: parent.verticalCenter
                                width: 3
                                height: parent.height - 6
                                radius: 1.5
                                color: root.kindColor(day.summary.kind)
                            }

                            RowLayout {
                                anchors.fill: parent
                                anchors.leftMargin: 7
                                anchors.rightMargin: 2
                                spacing: 1

                                StyledText {
                                    Layout.fillWidth: true
                                    text: day.summary.label
                                    font.pixelSize: Theme.labelSmall - 1
                                    font.weight: Font.DemiBold
                                }

                                StyledText {
                                    visible: day.summary.extra > 0
                                    text: `+${day.summary.extra}`
                                    font.pixelSize: Theme.labelSmall - 1
                                    color: Theme.textDim
                                }
                            }
                        }

                        StateLayer {
                            anchors.fill: parent
                            radius: Theme.shapeSmall
                            onClicked: root.selected = day.modelData
                        }
                    }
                }
            }
        }

        // ── The day ──────────────────────────────────────────────────────────
        Rectangle {
            Layout.preferredWidth: 230
            Layout.fillHeight: true
            radius: Theme.shapeMedium
            color: Theme.alpha(Theme.text, 0.04)
            border.width: 1
            border.color: Theme.border

            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 14
                spacing: 10

                RowLayout {
                    Layout.fillWidth: true

                    StyledText {
                        Layout.fillWidth: true
                        text: root.selected.toDateString() === root.now.toDateString() ? "Today" : Utils.formatDate(root.selected, "dddd, d MMMM")
                        font.pixelSize: Theme.titleSmall
                        font.weight: Font.DemiBold
                    }
                    IconButton {
                        visible: Calendar.configured
                        icon: "open_in_new"
                        size: 28
                        onClicked: Calendar.openInBrowser(root.selected)
                    }
                }

                StyledText {
                    visible: !Calendar.configured
                    Layout.fillWidth: true
                    wrapMode: Text.WordWrap
                    font.pixelSize: Theme.labelSmall
                    color: Theme.textFaint
                    text: "To see your Google Calendar events, add the calendar's private iCal address to ~/.local/share/quickshell/calendars.json."
                }

                StyledText {
                    visible: Calendar.configured && root.selectedEvents.length === 0
                    text: "No events"
                    color: Theme.textFaint
                }

                ListView {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    clip: true
                    spacing: 6
                    boundsBehavior: Flickable.StopAtBounds
                    model: root.selectedEvents

                    delegate: Rectangle {
                        id: ev

                        required property var modelData
                        readonly property string kind: root.category(modelData)
                        // Days off and classes get a card; payments and the rest, one line.
                        readonly property bool card: kind === "holiday" || kind === "class"

                        width: ListView.view.width
                        implicitHeight: evText.implicitHeight + (card ? 16 : 6)
                        height: implicitHeight
                        radius: Theme.shapeSmall
                        color: card ? Theme.surfaceContainerHigh : "transparent"

                        Rectangle {
                            x: ev.card ? 7 : 6
                            width: ev.card ? 4 : 6
                            height: ev.card ? parent.height - 12 : 6
                            anchors.verticalCenter: parent.verticalCenter
                            radius: width / 2
                            color: root.kindColor(ev.kind)
                        }

                        ColumnLayout {
                            id: evText
                            anchors.left: parent.left
                            anchors.leftMargin: 18
                            anchors.right: parent.right
                            anchors.rightMargin: 8
                            anchors.verticalCenter: parent.verticalCenter
                            spacing: 0

                            StyledText {
                                Layout.fillWidth: true
                                text: ev.kind === "holiday" ? root.shortTitle(ev.modelData) : ev.modelData.title
                                font.pixelSize: ev.card ? Theme.labelLarge : Theme.labelMedium
                                font.weight: ev.card ? Font.DemiBold : Font.Normal
                                wrapMode: Text.WordWrap
                                maximumLineCount: ev.card ? 4 : 2
                            }
                            StyledText {
                                visible: ev.card || !ev.modelData.allDay
                                Layout.fillWidth: true
                                text: (ev.modelData.allDay ? "All day" : `${Utils.formatDate(ev.modelData.start, "HH:mm")} – ${Utils.formatDate(ev.modelData.end, "HH:mm")}`) + (ev.modelData.location ? `  ·  ${ev.modelData.location}` : "")
                                font.pixelSize: Theme.labelSmall
                                color: Theme.textDim
                                wrapMode: Text.WordWrap
                                maximumLineCount: 2
                            }
                        }

                        StateLayer {
                            anchors.fill: parent
                            radius: ev.radius
                            onClicked: Calendar.openInBrowser(ev.modelData.start)
                        }
                    }
                }

                StyledText {
                    visible: Calendar.errors.length > 0
                    Layout.fillWidth: true
                    wrapMode: Text.WordWrap
                    font.pixelSize: Theme.labelSmall
                    color: Theme.warning
                    text: "Could not update: " + Calendar.errors.join("; ")
                }
            }
        }
    }
}
