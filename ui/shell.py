import tkinter as tk
from tkinter import ttk

from ui.theme import (
    BG,
    BORDER,
    MUTED,
    PALE,
    PURPLE,
    PURPLE_DARK,
    SURFACE,
    TEXT,
    Card,
    draw_icon,
    rounded_rect,
)


class AppShell(tk.Frame):
    def __init__(self, app):
        super().__init__(app.root, bg=BG)
        self.app = app
        self.pack(fill="both", expand=True)
        self.sidebar = tk.Canvas(self, bg=BG, highlightthickness=0)
        self.center = Card(self, padding=20, radius=26, outer_background=BG)
        self.right = tk.Canvas(self, bg=BG, highlightthickness=0)
        self.header = tk.Canvas(self.center.body, bg=SURFACE, height=76, highlightthickness=0)
        self.header.pack(fill="x")
        self.search_text = tk.StringVar()
        self.search_entry = tk.Entry(
            self.header,
            textvariable=self.search_text,
            font=app.body_font,
            bg="#F6F3FD",
            fg=MUTED,
            insertbackground=PURPLE,
            bd=0,
            highlightthickness=0,
        )
        self.placeholder = "Search tasks, goals, habits..."
        self.search_text.set(self.placeholder)
        self.search_entry.bind("<FocusIn>", self.focus_search)
        self.search_entry.bind("<FocusOut>", self.leave_search)
        self.search_entry.bind("<Return>", self.search)
        self.notebook = ttk.Notebook(self.center.body, style="Hidden.TNotebook")
        self.notebook.pack(fill="both", expand=True)
        self.status_label = tk.Label(
            self.center.body,
            textvariable=app.status,
            bg=SURFACE,
            fg=MUTED,
            font=app.small_font,
            anchor="w",
        )
        self.status_label.pack(side="bottom", fill="x", pady=(6, 0))
        self.bind("<Configure>", self.layout)
        self.header.bind("<Configure>", self.draw_header)
        self.sidebar.bind("<Configure>", lambda event: self.draw_sidebar())
        self.right.bind("<Configure>", lambda event: self.draw_profile())

    def text(self, canvas, x, y, text, size=18, bold=False, color=TEXT, **options):
        return canvas.create_text(
            x,
            y,
            text=text,
            fill=color,
            anchor="nw",
            font=(self.app.font_family, -size, "bold" if bold else "normal"),
            **options,
        )

    def click(self, canvas, tag, callback):
        canvas.tag_bind(tag, "<Button-1>", lambda event: callback())
        canvas.tag_bind(tag, "<Enter>", lambda event: canvas.configure(cursor="hand2"))
        canvas.tag_bind(tag, "<Leave>", lambda event: canvas.configure(cursor=""))

    def layout(self, event=None):
        if event is not None and event.widget is not self:
            return
        width, height = self.winfo_width(), self.winfo_height()
        if width < 100:
            return
        margin = max(16, round(width * 28 / 1463))
        gap = 15
        left = round(width * 278 / 1463)
        right = round(width * 352 / 1463)
        middle = width - margin * 2 - gap * 2 - left - right
        self.sidebar.place(x=margin, y=margin, width=left, height=height - margin * 2)
        self.center.place(x=margin + left + gap, y=margin, width=middle, height=height - margin * 2)
        self.right.place(
            x=width - margin - right, y=margin, width=right, height=height - margin * 2
        )

    def draw_sidebar(self):
        canvas = self.sidebar
        canvas.delete("all")
        width, height = canvas.winfo_width(), canvas.winfo_height()
        if width < 20:
            return
        rounded_rect(canvas, 2, 5, width - 1, height - 1, 26, fill="#EEEAF6", outline="")
        rounded_rect(canvas, 1, 1, width - 3, height - 5, 26, fill=SURFACE, outline="#F1EEF8")
        draw_icon(canvas, "calendar", 38, 34, 35, PURPLE)
        self.text(canvas, 91, 34, "Smart", 27, True)
        self.text(canvas, 164, 34, "Life", 27, True, PURPLE)
        names = ("Dashboard", "Tasks", "Goals", "Habits", "Schedule", "Analytics", "Settings")
        for index, name in enumerate(names):
            y = 114 + index * 65
            selected = name == self.app.current_page
            tag = f"nav-{name}"
            rounded_rect(
                canvas,
                16,
                y,
                width - 18,
                y + 57,
                16,
                fill=PALE if selected else SURFACE,
                outline="",
                tags=tag,
            )
            draw_icon(
                canvas, name.lower(), 40, y + 16, 25, PURPLE_DARK if selected else MUTED, tags=tag
            )
            self.text(
                canvas, 87, y + 15, name, 21, selected, PURPLE_DARK if selected else TEXT, tags=tag
            )
            self.click(canvas, tag, lambda page=name: self.app.select_page(page))
        y = max(610, height - 134)
        rounded_rect(
            canvas, 25, y, width - 25, y + 98, 18, fill="#F7F3FF", outline="#DDD5F3", tags="create"
        )
        self.text(canvas, 51, y + 21, "Create\nNew Task", 20, True, tags="create")
        canvas.create_oval(
            width - 85, y + 27, width - 40, y + 72, fill=PURPLE, outline="#A77CFF", tags="create"
        )
        draw_icon(canvas, "plus", width - 75, y + 37, 25, SURFACE, tags="create")
        self.click(canvas, "create", self.app.new_task)

    def draw_header(self, event=None):
        canvas = self.header
        canvas.delete("all")
        width = canvas.winfo_width()
        rounded_rect(canvas, 3, 7, width - 76, 62, 16, fill="#F1EDF8", outline="")
        rounded_rect(canvas, 2, 3, width - 77, 58, 16, fill="#F6F3FD", outline="#DED8EF")
        draw_icon(canvas, "search", 22, 18, 23, MUTED, tags="search")
        self.search_entry.place(x=58, y=17, width=max(20, width - 154), height=28)
        draw_icon(canvas, "bell", width - 44, 17, 30, MUTED, tags="updates")
        if self.app.updates:
            canvas.create_oval(
                width - 23,
                10,
                width - 11,
                22,
                fill=PURPLE,
                outline=SURFACE,
                width=2,
                tags="updates",
            )
        self.click(canvas, "updates", self.app.show_updates)
        self.click(canvas, "search", self.search)

    def focus_search(self, event=None):
        if self.search_text.get() == self.placeholder:
            self.search_text.set("")
        self.search_entry.configure(fg=TEXT)

    def leave_search(self, event=None):
        if not self.search_text.get().strip():
            self.search_text.set(self.placeholder)
            self.search_entry.configure(fg=MUTED)

    def search(self, event=None):
        query = self.search_text.get().strip()
        if query and query != self.placeholder:
            self.app.show_search(query)

    def draw_profile(self):
        canvas = self.right
        canvas.delete("all")
        width, height = canvas.winfo_width(), canvas.winfo_height()
        if width < 20:
            return
        tasks = self.app.tasks.all_tasks()
        completed = sum(task.is_done for task in tasks)
        percent = round(completed / len(tasks) * 100) if tasks else 0
        profile_height = min(398, round(height * 0.42))
        rounded_rect(canvas, 2, 5, width - 1, profile_height + 4, 25, fill="#EEEAF6", outline="")
        rounded_rect(canvas, 1, 1, width - 3, profile_height, 25, fill=SURFACE, outline="#F0EDF7")
        self.text(canvas, 24, 29, "My Profile", 24, True)
        self.text(canvas, 24, 67, f"{percent}% Task Completion", 18, color=MUTED)
        rounded_rect(canvas, 24, 105, width - 25, 118, 7, fill="#EBE8F5", outline="")
        if percent:
            rounded_rect(
                canvas, 24, 105, 24 + (width - 49) * percent / 100, 118, 7, fill=PURPLE, outline=""
            )
        avatar_size = min(144, max(72, profile_height - 254))
        x = (width - avatar_size) / 2
        y = 145
        rounded_rect(
            canvas,
            x,
            y,
            x + avatar_size,
            y + avatar_size,
            33,
            fill="#E7DCFF",
            outline="",
            tags="profile",
        )
        center = width / 2
        unit = avatar_size / 144
        canvas.create_oval(
            center - 22 * unit,
            y + 29 * unit,
            center + 22 * unit,
            y + 73 * unit,
            fill=PURPLE,
            outline="#AF84FF",
            tags="profile",
        )
        rounded_rect(
            canvas,
            center - 40 * unit,
            y + 79 * unit,
            center + 40 * unit,
            y + 119 * unit,
            25 * unit,
            fill=PURPLE,
            outline="#AF84FF",
            tags="profile",
        )
        canvas.create_text(
            center,
            profile_height - 72,
            text=self.app.profile["name"],
            font=(self.app.font_family, -23, "bold"),
            fill=TEXT,
            width=width - 30,
            tags="profile",
        )
        canvas.create_text(
            center,
            profile_height - 40,
            text=self.app.profile["subtitle"],
            font=(self.app.font_family, -18),
            fill=TEXT,
            width=width - 30,
            tags="profile",
        )
        self.click(canvas, "profile", lambda: self.app.select_page("Settings"))
        y = profile_height + 17
        card_height = min(160, max(145, (height - y - 85) / 2))
        end = y + 70 + card_height * 2 + 16
        rounded_rect(
            canvas, 1, y, width - 2, min(height - 5, end), 25, fill=SURFACE, outline="#F0EDF7"
        )
        self.text(canvas, 18, y + 21, "Ongoing Tasks", 23, True)
        self.text(canvas, width - 78, y + 25, "View All", 16, color=PURPLE_DARK, tags="all")
        self.click(canvas, "all", lambda: self.app.select_page("Tasks"))
        ongoing = self.app.tasks.tasks_by_priority()[:2]
        if not ongoing:
            self.text(
                canvas, 23, y + 90, "You're all caught up.", 17, color=MUTED, width=width - 48
            )
        for index, task in enumerate(ongoing):
            top = y + 65 + index * (card_height + 16)
            tag = f"task-{task.id}"
            rounded_rect(
                canvas,
                15,
                top + 4,
                width - 9,
                top + card_height + 4,
                22,
                fill="#F0EDF8",
                outline="",
                tags=tag,
            )
            rounded_rect(
                canvas,
                14,
                top,
                width - 10,
                top + card_height,
                22,
                fill=SURFACE,
                outline=BORDER,
                tags=tag,
            )
            rounded_rect(
                canvas, 31, top + 20, 65, top + 54, 10, fill="#F0ECFA", outline="", tags=tag
            )
            draw_icon(canvas, "file" if index == 0 else "book", 38, top + 26, 23, MUTED, tags=tag)
            title = task.title if len(task.title) <= 23 else task.title[:22] + "…"
            self.text(canvas, 78, top + 20, title, 19, True, tags=tag)
            label = "High" if task.priority <= 2 else "Medium" if task.priority == 3 else "Low"
            color = {"High": "#FFD2DE", "Medium": "#FFF0B9", "Low": "#D5EEFF"}[label]
            rounded_rect(
                canvas,
                78,
                top + 55,
                78 + len(label) * 8 + 18,
                top + 82,
                8,
                fill=color,
                outline="",
                tags=tag,
            )
            self.text(canvas, 87, top + 58, label, 14, color=TEXT, tags=tag)
            prerequisites = self.app.tasks.dependencies_of(task.id)
            done = sum(item.is_done for item in prerequisites)
            total = len(prerequisites) or 1
            self.text(canvas, width - 62, top + 60, f"{done} / {total}", 15, color=MUTED, tags=tag)
            rounded_rect(
                canvas, 39, top + 95, width - 30, top + 106, 6, fill="#EBE8F5", outline="", tags=tag
            )
            if done:
                rounded_rect(
                    canvas,
                    39,
                    top + 95,
                    39 + (width - 69) * done / total,
                    top + 106,
                    6,
                    fill=PURPLE,
                    outline="",
                    tags=tag,
                )
            draw_icon(canvas, "schedule", 38, top + 122, 20, MUTED, tags=tag)
            due = (
                f"Due {task.due_date:%b} {task.due_date.day}, {task.due_date.year}"
                if task.due_date
                else "No due date"
            )
            self.text(canvas, 69, top + 121, due, 15, color=MUTED, tags=tag)
            self.click(canvas, tag, lambda task_id=task.id: self.app.open_task(task_id))

    def refresh(self):
        self.draw_sidebar()
        self.draw_header()
        self.draw_profile()
