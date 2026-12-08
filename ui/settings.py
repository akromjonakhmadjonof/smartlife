import tkinter as tk
from tkinter import ttk

from ui.theme import Card, MUTED, SURFACE


class SettingsPage(tk.Frame):
    def __init__(self, app):
        super().__init__(app.notebook, bg=SURFACE)
        self.app = app
        self.name = tk.StringVar(self)
        self.subtitle = tk.StringVar(self)
        self.data_path = tk.StringVar(self, value=str(app.storage.path))
        self.load_profile()

        heading = ttk.Frame(self, padding=(18, 16, 18, 20))
        heading.pack(fill="x")
        ttk.Label(heading, text="Settings", font=app.title_font).pack(anchor="w")
        ttk.Label(heading, text="Make SmartLife feel like yours.", style="Muted.TLabel").pack(
            anchor="w", pady=(8, 0)
        )

        profile = Card(self, padding=24, height=290)
        profile.pack(fill="x", padx=8, pady=(0, 16))
        ttk.Label(profile.body, text="Profile details", font=app.heading_font).pack(anchor="w")
        ttk.Label(
            profile.body, text="Shown on your dashboard profile card.", style="Muted.TLabel"
        ).pack(anchor="w", pady=(6, 18))
        fields = ttk.Frame(profile.body)
        fields.pack(fill="x")
        fields.columnconfigure(1, weight=1)
        for row, (label, variable) in enumerate((("Name", self.name), ("Subtitle", self.subtitle))):
            ttk.Label(fields, text=label).grid(row=row, column=0, sticky="w", padx=(0, 20), pady=6)
            ttk.Entry(fields, textvariable=variable).grid(row=row, column=1, sticky="ew", pady=6)
        actions = ttk.Frame(profile.body)
        actions.pack(fill="x", pady=(18, 0))
        ttk.Button(
            actions, text="Save profile", command=self.save_profile, style="Primary.TButton"
        ).pack(side="left")
        ttk.Button(actions, text="Reset changes", command=self.load_profile).pack(
            side="left", padx=8
        )

        storage = Card(self, padding=24, height=244)
        storage.pack(fill="x", padx=8, pady=(0, 16))
        ttk.Label(storage.body, text="Your data", font=app.heading_font).pack(anchor="w")
        note = ttk.Label(
            storage.body,
            text="Your tasks, goals, habits, and schedule save automatically after each change.",
            style="Muted.TLabel",
            wraplength=560,
            justify="left",
        )
        note.pack(anchor="w", fill="x", pady=(9, 15))
        ttk.Label(storage.body, text="Saved file", font=app.small_font).pack(anchor="w")
        path = ttk.Label(
            storage.body,
            textvariable=self.data_path,
            font=app.small_font,
            foreground=MUTED,
            wraplength=560,
            justify="left",
        )
        path.pack(anchor="w", fill="x", pady=(5, 16))
        actions = ttk.Frame(storage.body)
        actions.pack(fill="x")
        ttk.Button(actions, text="Save data now", command=app.save, style="Primary.TButton").pack(
            side="left"
        )
        ttk.Button(actions, text="Refresh views", command=app.refresh).pack(side="left", padx=8)
        storage.body.bind(
            "<Configure>",
            lambda event: (
                note.configure(wraplength=max(200, event.width - 4)),
                path.configure(wraplength=max(200, event.width - 4)),
            ),
        )

    def load_profile(self):
        self.name.set(self.app.profile.get("name", "My profile"))
        self.subtitle.set(self.app.profile.get("subtitle", "SmartLife planner"))
        self.loaded_profile = (self.name.get(), self.subtitle.get())

    def save_profile(self):
        def update():
            name = self.name.get().strip()
            subtitle = self.subtitle.get().strip()
            if not name:
                raise ValueError("Enter a profile name.")
            if len(name) > 40 or len(subtitle) > 60:
                raise ValueError("Use up to 40 characters for your name and 60 for your subtitle.")
            self.app.profile.update(name=name, subtitle=subtitle)
            self.load_profile()

        self.app.perform(update, "Profile updated.")

    def refresh(self):
        # Refresh the saved profile without replacing edits that are still being typed.
        if (self.name.get(), self.subtitle.get()) == self.loaded_profile:
            self.load_profile()
        self.data_path.set(str(self.app.storage.path))
