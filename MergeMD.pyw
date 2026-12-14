import tkinter as tk
from tkinter import filedialog, messagebox
from pathlib import Path
from tkinterdnd2 import DND_FILES, TkinterDnD

class MarkdownMergerApp(TkinterDnD.Tk):
    def __init__(self):
        super().__init__()
        self.title("Markdown Folder Merger")
        self.geometry("480x320")
        self.resizable(False, False)

        self.source_folder = None
        self.dest_folder = None

        self._build_ui()

    def _build_ui(self):
        # Drop Zone Frame (Fixed relief value)
        self.drop_frame = tk.Frame(
            self, 
            bg="#f8f9fa", 
            highlightbackground="#888888", 
            highlightthickness=2,
            relief="solid"
        )
        self.drop_frame.pack(fill="both", expand=True, padx=15, pady=15)

        self.drop_label = tk.Label(
            self.drop_frame,
            text="Drag & Drop Source Folder Here",
            bg="#f8f9fa",
            font=("Arial", 11),
            fg="#444444"
        )
        self.drop_label.pack(expand=True)

        # Register Drag and Drop on both Frame and Label
        self.drop_frame.drop_target_register(DND_FILES)
        self.drop_frame.dnd_bind('<<Drop>>', self._on_drop)
        self.drop_label.drop_target_register(DND_FILES)
        self.drop_label.dnd_bind('<<Drop>>', self._on_drop)

        # Destination Selection Frame
        dest_frame = tk.Frame(self)
        dest_frame.pack(fill="x", padx=15, pady=5)

        self.dest_label = tk.Label(
            dest_frame, 
            text="Destination: Not selected", 
            anchor="w",
            font=("Arial", 9)
        )
        self.dest_label.pack(side="left", fill="x", expand=True)

        self.dest_btn = tk.Button(
            dest_frame, 
            text="Select Destination", 
            command=self._select_dest
        )
        self.dest_btn.pack(side="right")

        # Action Button
        self.merge_btn = tk.Button(
            self,
            text="Merge Markdown Files",
            bg="#0d6efd",
            fg="white",
            font=("Arial", 10, "bold"),
            relief="groove",
            pady=8,
            command=self._merge_files
        )
        self.merge_btn.pack(fill="x", padx=15, pady=15)

    def _on_drop(self, event):
        # Clean curly braces added by TkinterDnD when file paths contain spaces
        raw_path = event.data.strip("{}")
        path = Path(raw_path)

        if path.is_dir():
            self.source_folder = path
            self.drop_label.config(
                text=f"Selected Source:\n{path}", 
                fg="#000000"
            )
        else:
            messagebox.showerror("Error", "Please drag and drop a folder, not a file.")

    def _select_dest(self):
        folder = filedialog.askdirectory(title="Select Output Directory")
        if folder:
            self.dest_folder = Path(folder)
            self.dest_label.config(text=f"Destination: {self.dest_folder.name}")

    def _merge_files(self):
        if not self.source_folder:
            messagebox.showwarning("Warning", "Please drag and drop a source folder.")
            return

        if not self.dest_folder:
            messagebox.showwarning("Warning", "Please select a destination folder.")
            return

        md_files = sorted(list(self.source_folder.rglob("*.md")))

        if not md_files:
            messagebox.showinfo("No Files", "No .md files found in the source folder.")
            return

        output_file = self.dest_folder / "merged_output.md"

        try:
            with open(output_file, "w", encoding="utf-8") as outfile:
                for file_path in md_files:
                    outfile.write(f"\n\n<!-- Start of File: {file_path.relative_to(self.source_folder)} -->\n\n")
                    with open(file_path, "r", encoding="utf-8") as infile:
                        outfile.write(infile.read())
                        outfile.write("\n")

            messagebox.showinfo(
                "Success", 
                f"Merged {len(md_files)} Markdown files into:\n{output_file}"
            )
        except Exception as e:
            messagebox.showerror("Error", f"Failed to merge files: {str(e)}")

if __name__ == "__main__":
    app = MarkdownMergerApp()
    app.mainloop()