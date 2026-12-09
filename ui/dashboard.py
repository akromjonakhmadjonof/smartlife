import calendar
from datetime import date, datetime, timedelta
import tkinter as tk
from tkinter import font

from ui.theme import BORDER, MUTED, PALE, PURPLE, PURPLE_DARK, SURFACE, TEXT
from ui.theme import draw_icon, rounded_rect


class DashboardPage(tk.Frame):
    def __init__(self, app):
        super().__init__(app.notebook, background=SURFACE)
        self.app = app
        self.selected_day = date.today()
        self.month = self.selected_day.replace(day=1)
        self.fonts = {}
        self.canvas = tk.Canvas(self, background=SURFACE, highlightthickness=0, takefocus=True)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", lambda event: self.refresh())
        self.canvas.bind("<Left>", lambda event: self.change_month(-1))
        self.canvas.bind("<Right>", lambda event: self.change_month(1))
        self.canvas.bind("<Return>", lambda event: self.open_calendar())

    def text_font(self, size, bold=False, strike=False):
        key = (size, bold, strike)
        if key not in self.fonts:
            self.fonts[key] = font.Font(
                root=self,
                family=self.app.font_family,
                size=-size,
                weight="bold" if bold else "normal",
                overstrike=strike,
            )
        return self.fonts[key]

    def text(self, x, y, text, size=16, bold=False, fill=TEXT, **options):
        return self.canvas.create_text(
            x,
            y,
            text=text,
            fill=fill,
            font=self.text_font(size, bold),
            anchor=options.pop("anchor", "nw"),
            **options,
        )

    def shortened(self, text, width, size=16, bold=False):
        text = str(text)
        face = self.text_font(size, bold)
        if face.measure(text) <= width:
            return text
        while text and face.measure(text + "…") > width:
            text = text[:-1]
        return text + "…"

    def card(self, x, y, width, height, radius=20):
        rounded_rect(
            self.canvas,
            x,
            y + 4,
            x + width,
            y + height + 4,
            radius,
            fill="#F6F3FC",
            outline="",
        )
        rounded_rect(
            self.canvas,
            x,
            y,
            x + width,
            y + height,
            radius,
            fill=SURFACE,
            outline=BORDER,
            width=1,
        )

    def action(self, tag, callback):
        self.canvas.tag_bind(tag, "<Button-1>", lambda event: callback())
        self.canvas.tag_bind(tag, "<Enter>", lambda event: self.canvas.configure(cursor="hand2"))
        self.canvas.tag_bind(tag, "<Leave>", lambda event: self.canvas.configure(cursor=""))

    def change_month(self, amount):
        number = self.month.year * 12 + self.month.month - 1 + amount
        year, month = divmod(number, 12)
        if 1900 <= year <= 2100:
            self.month = date(year, month + 1, 1)
            self.refresh()

    def select_day(self, day):
        self.selected_day = day
        self.month = day.replace(day=1)
        self.app.tabs["Schedule"].select_day(day)
        self.refresh()

    def open_calendar(self):
        page = self.app.tabs["Schedule"]
        page.select_day(self.selected_day)
        window = page.open_calendar()
        window.on_select = self.select_day
        return window

    def toggle_task(self, task_id):
        task = self.app.tasks.get_task(task_id)
        action = self.app.tasks.reopen_task if task.is_done else self.app.tasks.complete_task
        message = "Task reopened." if task.is_done else "Task completed."
        self.app.perform(lambda: action(task_id), message)

    def draw_calendar(self, x, y, width, height):
        self.card(x, y, width, height)
        self.text(x + width / 2, y + 22, self.month.strftime("%B %Y"), 19, True, anchor="n")
        for direction, offset, amount in (("left", 25, -1), ("right", width - 44, 1)):
            tag = "month_" + direction
            self.canvas.create_rectangle(
                x + offset - 5, y + 16, x + offset + 27, y + 49, fill=SURFACE, outline="", tags=tag
            )
            draw_icon(self.canvas, "chevron_" + direction, x + offset, y + 23, 18, TEXT, tags=tag)
            self.action(tag, lambda step=amount: self.change_month(step))
        left = x + 15
        column = (width - 30) / 7
        for index, day_name in enumerate(("Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat")):
            self.text(left + column * (index + 0.5), y + 66, day_name, 12, fill=MUTED, anchor="n")
        weeks = calendar.Calendar(firstweekday=6).monthdayscalendar(
            self.month.year, self.month.month
        )
        row_height = (height - 102) / len(weeks)
        selection_size = min(32, row_height - 2)
        for row, week in enumerate(weeks):
            for col, number in enumerate(week):
                if not number:
                    continue
                day = self.month.replace(day=number)
                cx = left + column * (col + 0.5)
                cy = y + 94 + row_height * (row + 0.5)
                tag = f"day_{number}"
                selected = day == self.selected_day
                rounded_rect(
                    self.canvas,
                    cx - selection_size / 2,
                    cy - selection_size / 2,
                    cx + selection_size / 2,
                    cy + selection_size / 2,
                    8,
                    fill=PURPLE if selected else SURFACE,
                    outline="",
                    tags=tag,
                )
                self.text(
                    cx,
                    cy,
                    str(number),
                    15,
                    fill=SURFACE if selected else TEXT,
                    anchor="center",
                    tags=tag,
                )
                self.action(tag, lambda chosen=day: self.select_day(chosen))

    def draw_tasks(self, x, y, width, height, tasks):
        self.card(x, y, width, height)
        self.text(x + 23, y + 21, f"My Tasks ({len(tasks)})", 20, True, tags="all_tasks")
        self.action("all_tasks", lambda: self.app.select_page("Tasks"))
        self.canvas.create_line(x + 23, y + 54, x + width - 23, y + 54, fill=BORDER)
        if not tasks:
            self.text(
                x + width / 2,
                y + height / 2,
                "A little space for a fresh start.",
                15,
                fill=MUTED,
                anchor="center",
            )
            self.text(
                x + width / 2,
                y + height / 2 + 32,
                "+ Create your first task",
                15,
                fill=PURPLE_DARK,
                anchor="center",
                tags="create_task",
            )
            self.action("create_task", self.app.tabs["Tasks"].add_task)
            return
        row_height = (height - 64) / 5
        check_size = min(24, row_height - 5)
        badge_height = min(30, row_height - 4)
        text_size = 16 if width >= 320 else 14
        for index, task in enumerate(tasks[:5]):
            cy = y + 62 + row_height * (index + 0.5)
            tag = f"toggle_{task.id}"
            rounded_rect(
                self.canvas,
                x + 23,
                cy - check_size / 2,
                x + 23 + check_size,
                cy + check_size / 2,
                6,
                fill=PURPLE if task.is_done else SURFACE,
                outline=PURPLE if task.is_done else "#D1CCE5",
                width=2,
                tags=tag,
            )
            if task.is_done:
                draw_icon(self.canvas, "check", x + 27, cy - 8, 16, SURFACE, tags=tag)
            self.action(tag, lambda task_id=task.id: self.toggle_task(task_id))
            if task.priority <= 2:
                badge, color = "High", "#FFD1DB"
            elif task.priority == 3:
                badge, color = "Medium", "#FFF0B9"
            else:
                badge, color = "Low", "#D9EFFF"
            badge_width = 71 if badge == "Medium" else 52
            badge_x = x + width - 22 - badge_width
            rounded_rect(
                self.canvas,
                badge_x,
                cy - badge_height / 2,
                badge_x + badge_width,
                cy + badge_height / 2,
                8,
                fill=color,
                outline="",
            )
            self.text(badge_x + badge_width / 2, cy, badge, 13, anchor="center")
            title_tag = f"open_{task.id}"
            title = self.shortened(task.title, badge_x - x - 72, text_size)
            self.canvas.create_text(
                x + 62,
                cy,
                text=title,
                font=self.text_font(text_size, strike=task.is_done),
                fill=MUTED if task.is_done else TEXT,
                anchor="w",
                tags=title_tag,
            )
            self.action(title_tag, lambda task_id=task.id: self.app.open_task(task_id))

    def draw_completion(self, x, y, width, height, completed, total):
        self.card(x, y, width, height)
        percent = round(completed / total * 100) if total else 0
        diameter = min(width - 40, height - 35)
        cx, cy = x + width / 2, y + height / 2
        left, top = cx - diameter / 2, cy - diameter / 2
        box = (left, top, left + diameter, top + diameter)
        self.canvas.create_oval(*box, outline="#E1D3FF", width=12)
        if percent:
            self.canvas.create_arc(
                *box, start=90, extent=-percent * 3.6, style="arc", outline=PURPLE, width=12
            )
        self.text(cx, cy - 29, f"{percent}%", 40 if diameter > 160 else 32, True, anchor="center")
        self.text(cx, cy + 12, "Completed", 17, anchor="center")
        self.text(cx, cy + 36, f"({completed} of {total} tasks)", 15, anchor="center")

    def draw_counts(self, x, y, width, height, completed, due, total):
        gap = 12
        row_height = (height - 2 * gap) / 3
        rows = (
            ("Completed", completed, "check", "#DDFBEF", "#19C895"),
            ("Due Today", due, "clock", PALE, PURPLE),
            ("Total Tasks", total, "list", "#E0F2FF", "#159CF5"),
        )
        for index, (label, value, icon, background, accent) in enumerate(rows):
            top = y + index * (row_height + gap)
            self.card(x, top, width, row_height, 17)
            side = min(47, row_height - 24)
            icon_y = top + (row_height - side) / 2
            rounded_rect(
                self.canvas,
                x + 25,
                icon_y,
                x + 25 + side,
                icon_y + side,
                12,
                fill=background,
                outline="",
            )
            draw_icon(
                self.canvas, icon, x + 25 + (side - 27) / 2, icon_y + (side - 27) / 2, 27, accent
            )
            text_x = x + 25 + side + 28
            self.text(text_x, top + row_height * 0.26, label, 15, anchor="w")
            self.text(text_x, top + row_height * 0.68, str(value), 28, True, anchor="w")

    def update_time(self, value):
        try:
            moment = datetime.fromisoformat(value)
        except (TypeError, ValueError):
            return ""
        day = "Today" if moment.date() == date.today() else moment.strftime("%b %d")
        return f"{day}, {moment.strftime('%I:%M %p').lstrip('0')}"

    def draw_updates(self, x, y, width, height):
        self.text(x + 18, y, "Recent Updates", 22, True)
        self.text(
            x + width - 14, y + 2, "View All", 16, fill=PURPLE_DARK, anchor="ne", tags="updates"
        )
        self.action("updates", self.app.show_updates)
        top = y + 41
        card_height = max(65, height - 44)
        self.card(x + 16, top, width - 24, card_height, 17)
        updates = self.app.updates[:2]
        if not updates:
            self.text(x + 35, top + 20, "Your latest changes will appear here.", 15, fill=MUTED)
            return
        row_height = card_height / 2
        for index, update in enumerate(updates):
            cy = top + row_height * (index + 0.5)
            if index:
                self.canvas.create_line(
                    x + 17, top + row_height, x + width - 9, top + row_height, fill=BORDER
                )
            detail = update.get("detail", "")
            completed = "completed" in detail.lower()
            rounded_rect(
                self.canvas,
                x + 32,
                cy - 16,
                x + 64,
                cy + 16,
                8,
                fill="#99EDD3" if completed else "#F0EAFF",
                outline="",
            )
            draw_icon(
                self.canvas,
                "check" if completed else "plus",
                x + 38,
                cy - 10,
                20,
                SURFACE if completed else TEXT,
            )
            self.text(
                x + 82,
                cy,
                self.shortened(update.get("title", "Update"), width * 0.38 - 94, 14, True),
                14,
                True,
                anchor="w",
            )
            self.text(
                x + width * 0.38,
                cy,
                self.shortened(detail, width * 0.32 - 12, 13),
                13,
                fill=MUTED,
                anchor="w",
            )
            self.text(
                x + width - 24, cy, self.update_time(update.get("at")), 12, fill=MUTED, anchor="e"
            )

    def refresh(self):
        if not self.winfo_exists():
            return
        canvas = self.canvas
        canvas.delete("all")
        canvas.configure(cursor="")
        width = max(580, canvas.winfo_width())
        height = max(630, canvas.winfo_height())
        gap = 20
        header = 106 if height >= 820 else 94
        # Reserve room for both update rows before sizing the larger cards.
        scale = min(1.0, (height - header - gap - 24 - 145) / 570)
        side = 10
        inner = width - 2 * side
        top_height = 305 * scale
        bottom_height = 265 * scale
        left_width = (inner - gap) / 2
        tasks = self.app.tasks.all_tasks()
        completed = sum(task.is_done for task in tasks)
        due = len(self.app.tasks.tasks_due_on(date.today()))
        self.text(24, 13, "Dashboard", 30, True)
        today = date.today()
        self.text(24, 57, f"{today:%a, %b} {today.day}, {today.year}", 18, fill=MUTED)
        start = self.selected_day - timedelta(days=self.selected_day.weekday())
        end = start + timedelta(days=6)
        week = f"{start:%b} {start.day} – {end:%b} {end.day}, {end.year}"
        pill_width = min(252, width * 0.38)
        pill_x = width - pill_width - 20
        rounded_rect(
            canvas,
            pill_x,
            26,
            pill_x + pill_width,
            74,
            14,
            fill=SURFACE,
            outline=BORDER,
            width=1,
            tags="date_range",
        )
        draw_icon(canvas, "schedule", pill_x + 15, 40, 20, MUTED, tags="date_range")
        self.text(pill_x + 45, 50, week, 14 if width > 650 else 12, anchor="w", tags="date_range")
        canvas.create_line(
            pill_x + pill_width - 23,
            47,
            pill_x + pill_width - 17,
            53,
            pill_x + pill_width - 11,
            47,
            fill=MUTED,
            width=2,
            tags="date_range",
        )
        self.action("date_range", self.open_calendar)
        self.draw_calendar(side, header, left_width, top_height)
        self.draw_tasks(side + left_width + gap, header, left_width, top_height, tasks)
        second_y = header + top_height + gap
        ring_width = inner * 0.38
        self.draw_completion(side, second_y, ring_width, bottom_height, completed, len(tasks))
        self.draw_counts(
            side + ring_width + gap,
            second_y,
            inner - ring_width - gap,
            bottom_height,
            completed,
            due,
            len(tasks),
        )
        updates_y = second_y + bottom_height + 24
        self.draw_updates(side, updates_y, inner, height - updates_y - 10)
