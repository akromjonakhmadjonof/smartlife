import tkinter as tk
from tkinter import ttk
from tkinter.scrolledtext import ScrolledText


class FeaturePage(ttk.Frame):
    def __init__(self, app, name, subtitle, summary_titles, details_title):
        super().__init__(app.notebook, padding=20)
        self.app = app
        ttk.Label(self, text=name, font=app.title_font).pack(anchor="w")
        ttk.Label(self, text=subtitle).pack(anchor="w", pady=(4, 16))
        summaries = ttk.Frame(self)
        summaries.pack(fill="x")
        self.summary_vars = []
        for column, title in enumerate(summary_titles):
            summaries.columnconfigure(column, weight=1, uniform="summary")
            card = ttk.LabelFrame(summaries, text=title, padding=(14, 8))
            card.grid(
                row=0,
                column=column,
                sticky="nsew",
                padx=(0 if column == 0 else 6, 0 if column == 2 else 6),
            )
            value = tk.StringVar(self, value="0")
            self.summary_vars.append(value)
            ttk.Label(card, textvariable=value, font=app.value_font).pack(anchor="w")
        self.body = ttk.LabelFrame(self, text=details_title, padding=12)
        self.body.pack(fill="both", expand=True, pady=(16, 0))

    def set_summary(self, *values):
        for variable, value in zip(self.summary_vars, values):
            variable.set(str(value))

    def selected_id(self):
        selection = self.tree.selection()
        if selection:
            return selection[0]
        self.app.show_error("Select an item first.")
        return None


def add_buttons(parent, actions):
    row = ttk.Frame(parent)
    row.pack(fill="x", pady=(0, 8))
    for label, command in actions:
        ttk.Button(row, text=label, command=command).pack(side="left", padx=(0, 4))
    return row


def clear_tree(tree):
    selection = tree.selection()
    tree.delete(*tree.get_children())
    return selection


def restore_selection(tree, selection):
    if selection and tree.exists(selection[0]):
        tree.selection_set(selection[0])


def make_tree(parent, columns, hierarchy=False):
    frame = ttk.Frame(parent)
    frame.pack(fill="both", expand=True, pady=(8, 0))
    frame.rowconfigure(0, weight=1)
    frame.columnconfigure(0, weight=1)
    tree = ttk.Treeview(
        frame,
        columns=[column[0] for column in columns],
        show="tree headings" if hierarchy else "headings",
        selectmode="browse",
        height=7,
    )
    for key, label, width in columns:
        tree.heading(key, text=label)
        tree.column(key, width=width, minwidth=60, stretch=True)
    if hierarchy:
        tree.column("#0", width=250, minwidth=150)
        tree.heading("#0", text="Goal")
    vertical = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
    horizontal = ttk.Scrollbar(frame, orient="horizontal", command=tree.xview)
    tree.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
    tree.grid(row=0, column=0, sticky="nsew")
    vertical.grid(row=0, column=1, sticky="ns")
    horizontal.grid(row=1, column=0, sticky="ew")
    return tree


def choose_id(tree):
    selection = tree.selection()
    if not selection:
        raise ValueError("Select an item first.")
    return selection[0]


def show_form(app, title, fields, on_submit):
    window = tk.Toplevel(app.root)
    window.title(title)
    window.transient(app.root)
    window.resizable(False, False)
    frame = ttk.Frame(window, padding=20)
    frame.pack(fill="both", expand=True)
    variables = {}
    first = None
    for row, (key, label, initial, choices) in enumerate(fields):
        ttk.Label(frame, text=label).grid(row=row, column=0, sticky="nw", padx=(0, 18), pady=6)
        variable = tk.StringVar(window, value=str(initial))
        variables[key] = variable
        if choices is not None:
            widget = ttk.Combobox(
                frame, textvariable=variable, values=list(choices), state="readonly", width=32
            )
        else:
            widget = ttk.Entry(frame, textvariable=variable, width=35)
        widget.grid(row=row, column=1, sticky="ew", pady=6)
        first = first or widget

    def submit(event=None):
        # Keep dropdown labels exact; nested goals use leading spaces.
        values = {}
        for key, _, _, choices in fields:
            value = variables[key].get()
            values[key] = value.strip() if choices is None else value
        if app.perform(lambda: on_submit(values), f"{title} saved."):
            window.destroy()

    buttons = ttk.Frame(frame)
    buttons.grid(row=len(fields), column=0, columnspan=2, sticky="e", pady=(16, 0))
    ttk.Button(buttons, text="Cancel", command=window.destroy).pack(side="left", padx=6)
    ttk.Button(buttons, text="Save", command=submit).pack(side="left")
    window.bind("<Return>", submit)
    window.bind("<Escape>", lambda event: window.destroy())
    window.grab_set()
    if first is not None:
        first.focus_set()
    window.variables = variables
    window.submit = submit
    return window


def show_text(app, title, text):
    # Keep details usable when opened from a modal dialog.
    parent = app.root.grab_current() or app.root
    window = tk.Toplevel(parent)
    window.title(title)
    window.transient(parent)
    window.geometry("620x440")
    window.minsize(420, 300)
    frame = ttk.Frame(window, padding=18)
    frame.pack(fill="both", expand=True)
    body = ScrolledText(
        frame,
        wrap="word",
        font=app.body_font,
        padx=12,
        pady=12,
        relief="flat",
        width=50,
        height=14,
    )
    body.pack(fill="both", expand=True)
    body.insert("1.0", text)
    body.configure(state="disabled")
    ttk.Button(frame, text="Close", command=window.destroy).pack(anchor="e", pady=(12, 0))
    window.bind("<Escape>", lambda event: window.destroy())
    return window
