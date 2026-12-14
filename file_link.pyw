import ctypes
from ctypes import wintypes
import tkinter as tk
from tkinter import ttk


def get_unc_path(local_path: str) -> str:
    """Converts a local or mapped drive path (e.g., Z:\\Folder\\file.txt)

    into a full server UNC path (e.g., \\ServerName\\Share\\Folder\\file.txt).
    """
    # Strip quotes, whitespace, and formatting artifact characters
    cleaned = local_path.strip().strip('"').strip("'")

    if not cleaned:
        return ""

    # Check if path starts with a drive letter (e.g., "Z:")
    if len(cleaned) >= 2 and cleaned[1] == ":":
        drive = cleaned[:2].upper()

        # Buffer setup for Windows API call
        buffer = ctypes.create_unicode_buffer(1024)
        buffer_len = wintypes.DWORD(1024)

        # Call Windows WNetGetConnectionW to resolve mapped drive to UNC
        mpr = ctypes.WinDLL("mpr")
        result = mpr.WNetGetConnectionW(
            drive, buffer, ctypes.byref(buffer_len)
        )

        # Result 0 indicates success (NO_ERROR)
        if result == 0:
            return buffer.value + cleaned[2:]

    # If it's not a mapped drive or already a UNC path, return cleaned path
    return cleaned


class PathResolverApp:

    def __init__(self, root):
        self.root = root
        self.root.title("Server Path Resolver")
        self.root.geometry("520x220")
        self.root.resizable(False, False)

        # UI Styling
        style = ttk.Style()
        style.theme_use("clam")

        # Main Layout Frame
        frame = ttk.Frame(root, padding=20)
        frame.pack(fill=tk.BOTH, expand=True)

        # Label
        lbl_instruction = ttk.Label(
            frame,
            text="Paste file path below:",
            font=("Segoe UI", 10, "bold"),
        )
        lbl_instruction.pack(anchor="w", pady=(0, 5))

        # Text Box Entry
        self.path_entry = ttk.Entry(frame, font=("Segoe UI", 10))
        self.path_entry.pack(fill=tk.X, pady=(0, 15))
        self.path_entry.focus()

        # Bind Enter key to trigger conversion
        self.path_entry.bind("<Return>", lambda event: self.convert_and_copy())

        # Convert Button
        self.btn_convert = ttk.Button(
            frame, text="Convert & Copy to Clipboard", command=self.convert_and_copy
        )
        self.btn_convert.pack(fill=tk.X, ipady=4, pady=(0, 15))

        # Output / Status Label
        self.lbl_status = ttk.Label(
            frame,
            text="",
            font=("Segoe UI", 9, "italic"),
            foreground="#2e7d32",
            wraplength=480,
        )
        self.lbl_status.pack(anchor="w")

    def convert_and_copy(self):
        raw_input = self.path_entry.get()

        if not raw_input.strip():
            self.lbl_status.config(
                text="⚠️ Please enter a file path.", foreground="#d32f2f"
            )
            return

        unc_path = get_unc_path(raw_input)

        # Copy to Windows Clipboard
        self.root.clipboard_clear()
        self.root.clipboard_append(unc_path)
        self.root.update()  # Persist clipboard after window closes if needed

        # Update Status Message
        self.lbl_status.config(
            text=f"✓ Copied to clipboard:\n{unc_path}", foreground="#2e7d32"
        )


if __name__ == "__main__":
    root = tk.Tk()
    app = PathResolverApp(root)
    root.mainloop()