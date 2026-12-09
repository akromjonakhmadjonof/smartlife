import math
import tkinter as tk
from tkinter import font, ttk

BG = "#F8F7FD"
SURFACE = "#FFFFFF"
TEXT = "#100F23"
MUTED = "#555277"
PURPLE = "#8B4FFF"
PURPLE_DARK = "#7025ED"
PALE = "#EAE0FF"
BORDER = "#E9E5F4"


def rounded_rect(canvas, x1, y1, x2, y2, r=18, **options):
    r = max(0, min(r, (x2 - x1) / 2, (y2 - y1) / 2))
    points = []
    # Sample each corner so the same rounded shape works on every canvas.
    for center_x, center_y, start in (
        (x2 - r, y1 + r, -90),
        (x2 - r, y2 - r, 0),
        (x1 + r, y2 - r, 90),
        (x1 + r, y1 + r, 180),
    ):
        for step in range(13):
            angle = math.radians(start + step * 90 / 12)
            points.extend((center_x + r * math.cos(angle), center_y + r * math.sin(angle)))
    return canvas.create_polygon(points, **options)


def draw_icon(canvas, name, x, y, size=24, color=MUTED, tags=()):
    scale = size / 24
    items = []

    def points(values):
        return [
            x + value * scale if index % 2 == 0 else y + value * scale
            for index, value in enumerate(values)
        ]

    def line(*values, **options):
        items.append(
            canvas.create_line(
                *points(values),
                fill=color,
                width=1.8 * scale,
                capstyle="round",
                joinstyle="round",
                tags=tags,
                **options
            )
        )

    def oval(a, b, c, d, fill=""):
        items.append(
            canvas.create_oval(
                *points((a, b, c, d)), outline=color, width=1.8 * scale, fill=fill, tags=tags
            )
        )

    def box(a, b, c, d):
        items.append(
            rounded_rect(
                canvas,
                *points((a, b, c, d)),
                r=2 * scale,
                outline=color,
                width=1.8 * scale,
                fill="",
                tags=tags
            )
        )

    if name == "dashboard":
        for a, b in ((3, 3), (14, 3), (3, 14), (14, 14)):
            box(a, b, a + 7, b + 7)
    elif name in ("tasks", "check_square"):
        box(3, 3, 21, 21)
        line(7, 12, 10, 15, 17, 8)
    elif name == "goals":
        oval(2, 2, 22, 22)
        oval(7, 7, 17, 17)
        oval(10.5, 10.5, 13.5, 13.5, color)
    elif name == "habits":
        for a, b in ((3, 13), (10, 8), (17, 3)):
            box(a, b, a + 4, 21)
    elif name in ("schedule", "calendar"):
        box(3, 5, 21, 21)
        line(3, 10, 21, 10)
        line(7, 2, 7, 7)
        line(17, 2, 17, 7)
        if name == "calendar":
            oval(7, 14, 8, 15, color)
            oval(15, 14, 16, 15, color)
    elif name == "analytics":
        items.append(
            canvas.create_arc(
                *points((2, 2, 22, 22)),
                start=90,
                extent=270,
                style="arc",
                outline=color,
                width=1.8 * scale,
                tags=tags
            )
        )
        line(12, 2, 12, 12, 22, 12)
        line(15, 2, 15, 9, 22, 9)
    elif name == "settings":
        teeth = []
        for index in range(32):
            angle = index * math.pi / 16
            radius = 10 if index % 4 in (1, 2) else 8
            teeth.extend(
                (
                    x + (12 + math.cos(angle) * radius) * scale,
                    y + (12 + math.sin(angle) * radius) * scale,
                )
            )
        items.append(
            canvas.create_polygon(
                teeth, outline=color, fill="", width=1.6 * scale, joinstyle="round", tags=tags
            )
        )
        oval(8, 8, 16, 16)
    elif name == "search":
        oval(3, 3, 17, 17)
        line(16, 16, 22, 22)
    elif name == "bell":
        line(4, 18, 6, 15, 6, 9, 8, 5, 12, 3, 16, 5, 18, 9, 18, 15, 20, 18, smooth=True)
        line(4, 18, 20, 18)
        line(9, 21, 12, 22, 15, 21, smooth=True)
    elif name == "plus":
        line(12, 4, 12, 20)
        line(4, 12, 20, 12)
    elif name == "check":
        line(4, 12, 9, 17, 20, 6)
    elif name == "clock":
        oval(2, 2, 22, 22)
        line(12, 6, 12, 12, 16, 15)
    elif name == "list":
        for row in (5, 12, 19):
            oval(3, row - 1, 5, row + 1, color)
            line(9, row, 21, row)
    elif name == "chevron_left":
        line(15, 5, 8, 12, 15, 19)
    elif name == "chevron_right":
        line(9, 5, 16, 12, 9, 19)
    elif name == "chevron_down":
        line(5, 9, 12, 16, 19, 9)
    elif name == "book":
        line(12, 5, 8, 3, 3, 3, 3, 20, 8, 20, 12, 22, 16, 20, 21, 20, 21, 3, 16, 3, 12, 5, 12, 22)
    elif name == "file":
        line(5, 2, 15, 2, 20, 7, 20, 22, 5, 22, 5, 2)
        line(15, 2, 15, 7, 20, 7)
        line(8, 12, 16, 12)
        line(8, 17, 16, 17)
    return items


class Card(tk.Canvas):
    def __init__(
        self, parent, padding=20, radius=20, background=SURFACE, outer_background=None, **options
    ):
        if outer_background is None:
            try:
                outer_background = parent.cget("background")
            except tk.TclError:
                outer_background = SURFACE
        options.setdefault("height", 160)
        options.setdefault("width", 240)
        super().__init__(parent, bg=outer_background, highlightthickness=0, bd=0, **options)
        self.padding = padding
        self.radius = radius
        self.color = background
        self.body = tk.Frame(self, bg=background)
        self.content = self.create_window(padding, padding, window=self.body, anchor="nw")
        self.bind("<Configure>", self.redraw)

    def redraw(self, event=None):
        width, height = self.winfo_width(), self.winfo_height()
        if width < 10 or height < 10:
            return
        self.delete("surface")
        rounded_rect(
            self,
            2,
            5,
            width - 2,
            height - 1,
            self.radius,
            fill="#F0EDF8",
            outline="",
            tags="surface",
        )
        rounded_rect(
            self,
            1,
            1,
            width - 3,
            height - 5,
            self.radius,
            fill=self.color,
            outline=BORDER,
            width=1,
            tags="surface",
        )
        self.tag_lower("surface")
        self.itemconfigure(
            self.content,
            width=max(1, width - self.padding * 2),
            height=max(1, height - self.padding * 2 - 4),
        )


def configure_style(app):
    families = set(font.families(app.root))
    app.font_family = next(
        (family for family in ("Inter", "Helvetica Neue", "Arial") if family in families),
        "TkDefaultFont",
    )
    app.body_font = font.Font(root=app.root, family=app.font_family, size=-16)
    app.small_font = font.Font(root=app.root, family=app.font_family, size=-13)
    app.title_font = font.Font(root=app.root, family=app.font_family, size=-30, weight="bold")
    app.heading_font = font.Font(root=app.root, family=app.font_family, size=-20, weight="bold")
    app.value_font = font.Font(root=app.root, family=app.font_family, size=-34, weight="bold")
    style = ttk.Style(app.root)
    style.theme_use("clam")
    style.configure(
        ".",
        font=app.body_font,
        background=SURFACE,
        foreground=TEXT,
        bordercolor=BORDER,
        lightcolor=SURFACE,
        darkcolor=BORDER,
    )
    style.configure("TFrame", background=SURFACE)
    style.configure("TLabel", background=SURFACE, foreground=TEXT)
    style.configure("Muted.TLabel", foreground=MUTED)
    style.configure(
        "TButton",
        width=0,
        padding=(12, 8),
        background=SURFACE,
        foreground=TEXT,
        font=(app.font_family, -14),
        borderwidth=1,
        relief="flat",
        focuscolor=PALE,
    )
    style.map(
        "TButton",
        background=[("active", "#F4EFFF"), ("pressed", PALE)],
        foreground=[("disabled", "#AAA4BC")],
        bordercolor=[("focus", PURPLE)],
    )
    style.configure(
        "Primary.TButton",
        background=PURPLE,
        foreground=SURFACE,
        bordercolor=PURPLE,
        lightcolor=PURPLE,
        darkcolor=PURPLE,
    )
    style.map(
        "Primary.TButton",
        background=[("active", PURPLE_DARK), ("pressed", PURPLE_DARK)],
        foreground=[("disabled", "#D8CAEF"), ("!disabled", SURFACE)],
        bordercolor=[("!disabled", PURPLE)],
    )
    style.configure("Danger.TButton", foreground="#B44665")
    style.configure(
        "TEntry",
        padding=9,
        fieldbackground="#FCFBFF",
        foreground=TEXT,
        insertcolor=TEXT,
        borderwidth=1,
        relief="flat",
    )
    style.map("TEntry", bordercolor=[("focus", PURPLE)])
    style.configure(
        "TCombobox",
        padding=8,
        fieldbackground="#FCFBFF",
        background="#FCFBFF",
        foreground=TEXT,
        arrowcolor=MUTED,
        borderwidth=1,
    )
    style.map(
        "TCombobox",
        fieldbackground=[("readonly", "#FCFBFF")],
        foreground=[("readonly", TEXT)],
        background=[("readonly", "#FCFBFF")],
        bordercolor=[("focus", PURPLE)],
    )
    style.configure("TLabelframe", background=SURFACE, bordercolor=BORDER, relief="flat")
    style.configure(
        "TLabelframe.Label",
        background=SURFACE,
        foreground=TEXT,
        font=(app.font_family, -18, "bold"),
    )
    style.configure(
        "Treeview",
        background=SURFACE,
        fieldbackground=SURFACE,
        foreground=TEXT,
        rowheight=38,
        borderwidth=0,
        relief="flat",
        font=app.body_font,
    )
    style.configure(
        "Treeview.Heading",
        background="#FAF8FF",
        foreground=MUTED,
        padding=(8, 10),
        relief="flat",
        font=(app.font_family, -13, "bold"),
    )
    style.map("Treeview", background=[("selected", PALE)], foreground=[("selected", PURPLE_DARK)])
    style.map("Treeview.Heading", background=[("active", "#F4EFFF")])
    for name in ("Vertical.TScrollbar", "Horizontal.TScrollbar"):
        style.configure(
            name,
            background="#DAD3ED",
            troughcolor=SURFACE,
            borderwidth=0,
            arrowcolor=SURFACE,
            width=10,
            arrowsize=10,
        )
        style.map(name, background=[("active", "#C5B6E7")])
    style.configure(
        "TNotebook",
        background=SURFACE,
        borderwidth=0,
        tabmargins=0,
        bordercolor=SURFACE,
        lightcolor=SURFACE,
        darkcolor=SURFACE,
    )
    style.configure("Hidden.TNotebook", borderwidth=0, relief="flat", padding=0)
    style.layout("Hidden.TNotebook.Tab", [])
    style.configure("TProgressbar", background=PURPLE, troughcolor=PALE, borderwidth=0)
    light_window(app.root)
    app.root.option_add("*TCombobox*Listbox.font", app.body_font)
    app.root.option_add("*TCombobox*Listbox.background", SURFACE)
    app.root.option_add("*TCombobox*Listbox.foreground", TEXT)
    app.root.option_add("*TCombobox*Listbox.selectBackground", PALE)
    app.root.option_add("*TCombobox*Listbox.selectForeground", PURPLE_DARK)
    app.style = style


def setup_dialog(window, app):
    light_window(window)
    window.transient(app.root)


def light_window(window):
    window.configure(bg=BG)
    if window.tk.call("tk", "windowingsystem") == "aqua":

        def apply_appearance(event):
            if event.widget is window:
                try:
                    window.tk.call(
                        "tk::unsupported::MacWindowStyle", "appearance", window._w, "aqua"
                    )
                except tk.TclError:
                    pass

        # Set native colors once the window exists, without interrupting its construction.
        window.bind("<Map>", apply_appearance, add="+")
