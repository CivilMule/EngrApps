import os
import tkinter as tk
from tkinter import ttk
from tkinterdnd2 import DND_FILES, TkinterDnD


class FolderTreeApp(TkinterDnD.Tk):
    def __init__(self):
        super().__init__()

        self.title("Folder Structure Visualizer")
        self.geometry("700x550")
        self.minsize(500, 400)

        # Apply a clean theme
        style = ttk.Style(self)
        style.theme_use("clam")

        self._create_widgets()

    def _create_widgets(self):
        # Top Frame: Drag and Drop Target Area
        drop_frame = ttk.LabelFrame(self, text=" Drop Zone ", padding=15)
        drop_frame.pack(fill=tk.X, padx=10, pady=10)

        drop_label = ttk.Label(
            drop_frame,
            text="Drag and Drop a Folder Here",
            font=("Helvetica", 12, "bold"),
            anchor="center",
        )
        drop_label.pack(fill=tk.X, pady=10)

        # Register Drag and Drop on both frame and label
        for widget in (drop_frame, drop_label):
            widget.drop_target_register(DND_FILES)
            widget.dnd_bind("<<Drop>>", self._on_drop)

        # Bottom Frame: Diagnostic Console Output
        console_frame = ttk.LabelFrame(
            self, text=" Diagnostic Console ", padding=10
        )
        console_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

        # Text Console with Scrollbar
        self.console = tk.Text(
            console_frame,
            wrap=tk.NONE,
            font=("Consolas", 10),
            bg="#1e1e1e",
            fg="#d4d4d4",
            insertbackground="white",
            relief=tk.FLAT,
        )

        y_scroll = ttk.Scrollbar(
            console_frame, orient=tk.VERTICAL, command=self.console.yview
        )
        x_scroll = ttk.Scrollbar(
            console_frame, orient=tk.HORIZONTAL, command=self.console.xview
        )

        self.console.configure(
            yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set
        )

        # Layout scrollbars and console
        y_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        x_scroll.pack(side=tk.BOTTOM, fill=tk.X)
        self.console.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

    def _on_drop(self, event):
        # Extract path from drop event (handling potential braces on spaces in Windows/Linux)
        path = event.data.strip("{}")

        if not os.path.exists(path):
            self._log_to_console(
                f"[ERROR] Path does not exist: {path}\n", clear=True
            )
            return

        if not os.path.isdir(path):
            self._log_to_console(
                f"[ERROR] Dropped item is a file, not a folder: {path}\n",
                clear=True,
            )
            return

        # Clear and generate tree view
        self.console.delete("1.0", tk.END)
        self._log_to_console(f"=== DIAGNOSTIC CONSOLE: FOLDER STRUCTURE ===")
        self._log_to_console(f"Target Directory: {path}\n" + "-" * 50 + "\n")

        self._generate_tree(path)

    def _log_to_console(self, text, clear=False):
        if clear:
            self.console.delete("1.0", tk.END)
        self.console.insert(tk.END, text + "\n")
        self.console.see(tk.END)

    def _generate_tree(self, dir_path, prefix=""):
        """Recursively builds and prints a visual tree structure."""
        try:
            entries = sorted(
                os.listdir(dir_path), key=lambda s: s.lower()
            )
        except PermissionError:
            self.console.insert(tk.END, f"{prefix}└── [Permission Denied]\n")
            return

        entries_count = len(entries)
        for index, entry in enumerate(entries):
            full_path = os.path.join(dir_path, entry)
            is_last = index == entries_count - 1

            # Tree connector characters
            connector = "└── " if is_last else "├── "
            child_prefix = "    " if is_last else "│   "

            if os.path.isdir(full_path):
                self.console.insert(
                    tk.END, f"{prefix}{connector}📁 {entry}/\n"
                )
                self._generate_tree(full_path, prefix + child_prefix)
            else:
                self.console.insert(tk.END, f"{prefix}{connector}📄 {entry}\n")


if __name__ == "__main__":
    app = FolderTreeApp()
    app.mainloop()