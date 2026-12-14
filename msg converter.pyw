import os
import re
import html
import traceback
import tkinter as tk
from tkinter import ttk, messagebox
from tkinterdnd2 import DND_FILES, TkinterDnD
import extract_msg


def safe_filename(name: str) -> str:
    name = name.strip() if name else "untitled"
    name = re.sub(r'[\\/*?:"<>|]+', "_", name)
    name = re.sub(r"\s+", " ", name)
    return name[:150].strip() or "untitled"


def get_unique_path(path: str) -> str:
    if not os.path.exists(path):
        return path
    base, ext = os.path.splitext(path)
    i = 1
    while True:
        candidate = f"{base} ({i}){ext}"
        if not os.path.exists(candidate):
            return candidate
        i += 1


def clean_text(value):
    if value is None:
        return ""
    return str(value).replace("\r\n", "\n").replace("\r", "\n").strip()


def msg_to_text(msg_path: str):
    msg = extract_msg.Message(msg_path)
    try:
        subject = clean_text(getattr(msg, "subject", ""))
        sender = clean_text(getattr(msg, "sender", ""))
        to = clean_text(getattr(msg, "to", ""))
        cc = clean_text(getattr(msg, "cc", ""))
        date = clean_text(getattr(msg, "date", ""))
        body = clean_text(getattr(msg, "body", ""))

        lines = []
        if subject:
            lines.append(f"Subject: {subject}")
        if sender:
            lines.append(f"From: {sender}")
        if to:
            lines.append(f"To: {to}")
        if cc:
            lines.append(f"Cc: {cc}")
        if date:
            lines.append(f"Date: {date}")

        if lines:
            lines.append("")
        lines.append(body)

        return "\n".join(lines).strip() + "\n"
    finally:
        msg.close()


def msg_to_md(msg_path: str):
    msg = extract_msg.Message(msg_path)
    try:
        subject = clean_text(getattr(msg, "subject", ""))
        sender = clean_text(getattr(msg, "sender", ""))
        to = clean_text(getattr(msg, "to", ""))
        cc = clean_text(getattr(msg, "cc", ""))
        date = clean_text(getattr(msg, "date", ""))
        body = clean_text(getattr(msg, "body", ""))

        parts = []
        if subject:
            parts.append(f"# {subject}")
        else:
            parts.append("# Untitled Message")

        meta = []
        if sender:
            meta.append(f"**From:** {html.escape(sender)}")
        if to:
            meta.append(f"**To:** {html.escape(to)}")
        if cc:
            meta.append(f"**Cc:** {html.escape(cc)}")
        if date:
            meta.append(f"**Date:** {html.escape(date)}")

        if meta:
            parts.append("\n".join(meta))

        parts.append("")
        parts.append(body)
        return "\n\n".join(parts).strip() + "\n"
    finally:
        msg.close()


def parse_dropped_path(data: str) -> str:
    data = data.strip()
    if data.startswith("{") and data.endswith("}"):
        data = data[1:-1]
    if data.startswith('"') and data.endswith('"'):
        data = data[1:-1]
    return data


class MsgConverterApp(TkinterDnD.Tk):
    def __init__(self):
        super().__init__()
        self.title("MSG Folder Converter")
        self.geometry("640x360")
        self.minsize(640, 360)

        self.folder_path = tk.StringVar(value="Drop a folder here")
        self.format_var = tk.StringVar(value="txt")
        self.status_var = tk.StringVar(value="Ready")

        self._build_ui()

    def _build_ui(self):
        outer = ttk.Frame(self, padding=16)
        outer.pack(fill="both", expand=True)

        title = ttk.Label(outer, text="Drop a folder containing .msg files", font=("Segoe UI", 15, "bold"))
        title.pack(anchor="w")

        drop_frame = ttk.Frame(outer, relief="solid", padding=18)
        drop_frame.pack(fill="both", expand=True, pady=12)

        self.drop_label = ttk.Label(
            drop_frame,
            textvariable=self.folder_path,
            anchor="center",
            justify="center",
            font=("Segoe UI", 11)
        )
        self.drop_label.pack(fill="both", expand=True)

        drop_frame.drop_target_register(DND_FILES)
        drop_frame.dnd_bind("<<Drop>>", self.on_drop)

        controls = ttk.Frame(outer)
        controls.pack(fill="x", pady=(0, 10))

        ttk.Label(controls, text="Output format:").pack(side="left")
        ttk.Radiobutton(controls, text="TXT", value="txt", variable=self.format_var).pack(side="left", padx=8)
        ttk.Radiobutton(controls, text="MD", value="md", variable=self.format_var).pack(side="left", padx=8)

        self.convert_btn = ttk.Button(outer, text="Convert Folder", command=self.convert_folder)
        self.convert_btn.pack(anchor="e")

        status = ttk.Label(outer, textvariable=self.status_var, foreground="#444")
        status.pack(anchor="w", pady=(10, 0))

    def on_drop(self, event):
        path = parse_dropped_path(event.data)
        if os.path.isdir(path):
            self.folder_path.set(path)
            self.status_var.set("Folder loaded. Ready to convert.")
        else:
            messagebox.showerror("Invalid drop", "Please drop a folder, not a file.")

    def convert_folder(self):
        folder = self.folder_path.get()
        if not os.path.isdir(folder):
            messagebox.showerror("No folder", "Please drop a valid folder first.")
            return

        out_dir = os.path.join(folder, "converted")
        os.makedirs(out_dir, exist_ok=True)

        msg_files = []
        for root, _, files in os.walk(folder):
            if os.path.abspath(root) == os.path.abspath(out_dir):
                continue
            for f in files:
                if f.lower().endswith(".msg"):
                    msg_files.append(os.path.join(root, f))

        if not msg_files:
            messagebox.showinfo("No MSG files", "No .msg files were found in that folder.")
            return

        fmt = self.format_var.get()
        converted = 0
        failed = 0

        for msg_path in msg_files:
            try:
                msg = extract_msg.Message(msg_path)
                try:
                    subject = clean_text(getattr(msg, "subject", "")) or os.path.splitext(os.path.basename(msg_path))[0]
                finally:
                    msg.close()

                base_name = safe_filename(subject)
                out_path = os.path.join(out_dir, base_name + (".txt" if fmt == "txt" else ".md"))
                out_path = get_unique_path(out_path)

                content = msg_to_text(msg_path) if fmt == "txt" else msg_to_md(msg_path)
                with open(out_path, "w", encoding="utf-8", newline="\n") as f:
                    f.write(content)

                converted += 1
            except Exception:
                failed += 1

        self.status_var.set(f"Done. Converted {converted} file(s). Failed {failed}. Output: {out_dir}")
        messagebox.showinfo("Finished", f"Converted {converted} file(s).\nFailed: {failed}\nSaved in:\n{out_dir}")


if __name__ == "__main__":
    app = MsgConverterApp()
    app.mainloop()