from datetime import date, timedelta
import tkinter as tk

from ui.theme import BORDER, MUTED, PALE, PURPLE, SURFACE, TEXT, draw_icon, rounded_rect


class AnalyticsPage(tk.Frame):
    def __init__(self, app):
        super().__init__(app.notebook, bg=SURFACE)
        self.app = app
        self.canvas = tk.Canvas(self, bg=SURFACE, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", self.draw)
        self.refresh()

    def refresh(self):
        tasks = self.app.tasks.all_tasks()
        goals = self.app.goals.traverse()
        self.stats = {
            "tasks": len(tasks),
            "completed": sum(task.is_done for task in tasks),
            "overdue": len(self.app.tasks.overdue_tasks(date.today())),
            "goals": len(goals),
            "goals_completed": sum(goal.completed for goal, _ in goals),
        }
        self.days = [date.today() - timedelta(days=offset) for offset in range(6, -1, -1)]
        # Count actual check-in dates; task completion dates are not stored by the engine.
        self.daily_counts = [
            sum(
                day.isoformat() in habit.completed_dates
                for habit in self.app.habits.habits.values()
            )
            for day in self.days
        ]
        self.draw()

    def draw(self, event=None):
        canvas = self.canvas
        width, height = canvas.winfo_width(), canvas.winfo_height()
        if width < 100 or height < 100:
            return
        canvas.delete("all")
        family = self.app.font_family
        padding, gap = 8, 16

        def text(x, y, value, size=16, bold=False, color=TEXT, **options):
            canvas.create_text(
                x,
                y,
                text=value,
                anchor="nw",
                fill=color,
                font=(family, -size, "bold" if bold else "normal"),
                **options,
            )

        def card(x, y, w, h):
            rounded_rect(canvas, x, y + 4, x + w, y + h + 4, fill="#F3EFFA", outline="")
            rounded_rect(canvas, x, y, x + w, y + h, fill=SURFACE, outline=BORDER)

        text(18, 16, "Analytics", 30, True)
        text(18, 59, "A clear view of your progress.", color=MUTED)
        stat_width = (width - padding * 2 - gap * 2) / 3
        values = (
            ("Completed", self.stats["completed"], "check", "#DDFBF1", "#17BD8B"),
            ("In progress", self.stats["tasks"] - self.stats["completed"], "clock", PALE, PURPLE),
            ("Overdue", self.stats["overdue"], "calendar", "#FFE7EE", "#D96686"),
        )
        for index, (label, value, icon, background, color) in enumerate(values):
            x = padding + index * (stat_width + gap)
            card(x, 101, stat_width, 103)
            rounded_rect(canvas, x + 17, 123, x + 53, 159, r=10, fill=background, outline="")
            draw_icon(canvas, icon, x + 25, 131, size=20, color=color)
            text(x + 65, 120, label, 14, color=MUTED)
            text(x + 65, 145, str(value), 32, True)

        half = (width - padding * 2 - gap) / 2
        for index, (title, finished, total) in enumerate(
            (
                ("Tasks finished", self.stats["completed"], self.stats["tasks"]),
                ("Goals finished", self.stats["goals_completed"], self.stats["goals"]),
            )
        ):
            x = padding + index * (half + gap)
            card(x, 224, half, 148)
            percent = round(finished / total * 100) if total else 0
            text(x + 20, 242, title, 18, True)
            text(x + 20, 272, f"{percent}%", 32, True)
            text(x + 20, 313, f"{finished} of {total} completed", 14, color=MUTED)
            rounded_rect(canvas, x + 20, 344, x + half - 20, 352, r=4, fill=PALE, outline="")
            if percent:
                rounded_rect(
                    canvas,
                    x + 20,
                    344,
                    x + 20 + (half - 40) * percent / 100,
                    352,
                    r=4,
                    fill=PURPLE,
                    outline="",
                )

        chart_top = 392
        chart_height = max(200, height - chart_top - 14)
        card(padding, chart_top, width - padding * 2, chart_height)
        text(28, chart_top + 19, "Habits this week", 20, True)
        text(
            28,
            chart_top + 51,
            f"{sum(self.daily_counts)} check-ins over the last 7 days",
            14,
            color=MUTED,
        )
        left, right = 38, width - 38
        baseline = chart_top + chart_height - 40
        chart_space = max(65, baseline - chart_top - 100)
        maximum = max(1, len(self.app.habits.habits), *self.daily_counts)
        column = (right - left) / 7
        canvas.create_line(left, baseline, right, baseline, fill=BORDER)
        for index, (day, count) in enumerate(zip(self.days, self.daily_counts)):
            center = left + column * (index + 0.5)
            bar_width = min(42, column * 0.52)
            bar_height = chart_space * count / maximum
            if count:
                rounded_rect(
                    canvas,
                    center - bar_width / 2,
                    baseline - bar_height,
                    center + bar_width / 2,
                    baseline,
                    r=8,
                    fill=PURPLE if index == 6 else "#CBB2FF",
                    outline="",
                )
            canvas.create_text(
                center, baseline - bar_height - 13, text=str(count), fill=MUTED, font=(family, -13)
            )
            canvas.create_text(
                center, baseline + 20, text=day.strftime("%a"), fill=MUTED, font=(family, -13)
            )
