import tkinter as tk
from tkinter import messagebox

from ui.app import SmartLifeApp


def main():
    root = tk.Tk()
    try:
        SmartLifeApp(root)
    except (OSError, ValueError) as error:
        # Stop startup if the saved file cannot be opened safely.
        messagebox.showerror("SmartLife", f"Could not open your saved data: {error}", parent=root)
        root.destroy()
        return
    root.mainloop()


if __name__ == "__main__":
    main()
