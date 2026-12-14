import os
import sys
import subprocess
import webbrowser
import tkinter as tk
from tkinter import ttk, messagebox

def open_location(path_or_url):
    path_or_url = path_or_url.strip().strip('"\'')
    if not path_or_url:
        messagebox.showwarning("Empty Input", "Please enter or paste a valid file path or URL.")
        return

    # Handle Web / HTTP / HTTPS Links
    if path_or_url.startswith(("http://", "https://")):
        webbrowser.open(path_or_url)
        return

    # Handle local or UNC network paths
    target_path = os.path.abspath(path_or_url) if not path_or_url.startswith("\\\\") else path_or_url

    # If the path points to a file, target its parent folder
    if os.path.isfile(target_path):
        folder_path = os.path.dirname(target_path)
    elif os.path.isdir(target_path):
        folder_path = target_path
    else:
        # Fallback: if path doesn't exist directly (e.g. non-existent file in real folder), check parent
        parent = os.path.dirname(target_path)
        if os.path.exists(parent):
            folder_path = parent
        else:
            messagebox.showerror("Path Not Found", f"Cannot locate the target folder:\n{path_or_url}")
            return

    # Open folder according to OS
    try:
        if sys.platform == "win32":
            # If target is a file, open Explorer with the file selected
            if os.path.isfile(target_path):
                subprocess.run(["explorer", "/select,", os.path.normpath(target_path)])
            else:
                os.startfile(folder_path)
        elif sys.platform == "darwin":  # macOS
            subprocess.run(["open", folder_path])
        else:  # Linux / Unix
            subprocess.run(["xdg-open", folder_path])
    except Exception as e:
        messagebox.showerror("Error", f"Failed to open folder:\n{e}")


class PathOpenerApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Folder Opener")
        self.geometry("520x160")
        self.resizable(False, False)

        # Main layout container
        frame = ttk.Frame(self, padding="15")
        frame.pack(fill=tk.BOTH, expand=True)

        # Label
        lbl = ttk.Label(frame, text="Enter or paste a file path, network share, or URL:")
        lbl.pack(anchor=tk.W, pady=(0, 5))

        # Text Input
        self.entry = ttk.Entry(frame, width=60)
        self.entry.pack(fill=tk.X, pady=(0, 10))
        self.entry.focus()

        # Add context menu (Right-click paste) & keyboard shortcuts
        self.create_context_menu()
        self.entry.bind("<Return>", lambda event: self.handle_open())

        # Action Buttons
        btn_frame = ttk.Frame(frame)
        btn_frame.pack(fill=tk.X)

        paste_btn = ttk.Button(btn_frame, text="Paste & Open", command=self.paste_and_open)
        paste_btn.pack(side=tk.LEFT, padx=(0, 5))

        open_btn = ttk.Button(btn_frame, text="Open Folder", command=self.handle_open)
        open_btn.pack(side=tk.RIGHT)

    def handle_open(self):
        path_or_url = self.entry.get()
        open_location(path_or_url)

    def paste_and_open(self):
        try:
            clipboard_text = self.clipboard_get()
            self.entry.delete(0, tk.END)
            self.entry.insert(0, clipboard_text)
            self.handle_open()
        except tk.TclError:
            messagebox.showwarning("Clipboard Empty", "No readable text found in clipboard.")

    def create_context_menu(self):
        menu = tk.Menu(self.entry, tearoff=0)
        menu.add_command(label="Cut", command=lambda: self.entry.event_generate("<<Cut>>"))
        menu.add_command(label="Copy", command=lambda: self.entry.event_generate("<<Copy>>"))
        menu.add_command(label="Paste", command=lambda: self.entry.event_generate("<<Paste>>"))
        
        def show_menu(event):
            menu.tk_popup(event.x_root, event.y_root)

        self.entry.bind("<Button-3>", show_menu)  # Right click on Windows/Linux
        self.entry.bind("<Button-2>", show_menu)  # Right click on macOS


if __name__ == "__main__":
    app = PathOpenerApp()
    app.mainloop()