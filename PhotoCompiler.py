import os
import tkinter as tk
from tkinter import filedialog, messagebox
from docx import Document
from docx.shared import Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from TkinterDnD2 import DND_FILES, TkinterDnD

class PhotoToWordApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Photo to Word Document Generator")
        self.root.geometry("550x450")

        self.file_list = []

        # Header Label
        label = tk.Label(
            root, 
            text="Drag & Drop Photos Below (or use 'Add Photos')", 
            font=("Arial", 11, "bold")
        )
        label.pack(pady=10)

        # Drop Zone / File List Box
        self.listbox = tk.Listbox(root, selectmode=tk.EXTENDED, font=("Arial", 10))
        self.listbox.pack(fill=tk.BOTH, expand=True, padx=15, pady=5)

        # Register Tkinter Listbox as a Drop Target
        self.listbox.drop_target_register(DND_FILES)
        self.listbox.dnd_bind('<<Drop>>', self.handle_drop)

        # Buttons Panel
        btn_frame = tk.Frame(root)
        btn_frame.pack(fill=tk.X, padx=15, pady=12)

        btn_add = tk.Button(btn_frame, text="Add Photos", command=self.add_files_dialog)
        btn_add.pack(side=tk.LEFT, padx=3)

        btn_remove = tk.Button(btn_frame, text="Remove Selected", command=self.remove_selected)
        btn_remove.pack(side=tk.LEFT, padx=3)

        btn_clear = tk.Button(btn_frame, text="Clear All", command=self.clear_all)
        btn_clear.pack(side=tk.LEFT, padx=3)

        btn_generate = tk.Button(
            btn_frame, 
            text="Generate Word Doc", 
            bg="#2b579a", 
            fg="white", 
            font=("Arial", 10, "bold"), 
            command=self.generate_doc
        )
        btn_generate.pack(side=tk.RIGHT, padx=3)

    def add_files(self, paths):
        valid_exts = ('.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp')
        for path in paths:
            if os.path.isfile(path) and path.lower().endswith(valid_exts):
                if path not in self.file_list:
                    self.file_list.append(path)
                    self.listbox.insert(tk.END, os.path.basename(path))

    def handle_drop(self, event):
        # splitlist correctly parses paths containing spaces
        paths = self.root.tk.splitlist(event.data)
        self.add_files(paths)

    def add_files_dialog(self):
        paths = filedialog.askopenfilenames(
            title="Select Photos",
            filetypes=[("Image Files", "*.jpg *.jpeg *.png *.gif *.bmp *.webp")]
        )
        if paths:
            self.add_files(paths)

    def remove_selected(self):
        selected_indices = list(self.listbox.curselection())
        for idx in reversed(selected_indices):
            del self.file_list[idx]
            self.listbox.delete(idx)

    def clear_all(self):
        self.file_list.clear()
        self.listbox.delete(0, tk.END)

    def generate_doc(self):
        if not self.file_list:
            messagebox.showwarning("No Images", "Please drag in or select at least one photo first.")
            return

        # Ask user where to save the Word document
        save_path = filedialog.asksaveasfilename(
            defaultextension=".docx",
            filetypes=[("Word Document", "*.docx")],
            title="Save Word Document As"
        )

        if not save_path:
            return  # User canceled the save dialog

        try:
            doc = Document()

            for img_path in self.file_list:
                # Add and center picture
                img_para = doc.add_paragraph()
                img_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
                run = img_para.add_run()
                run.add_picture(img_path, width=Inches(5.0))

                # Extract cleaned-up filename for caption
                filename = os.path.basename(img_path)
                clean_name = os.path.splitext(filename)[0].replace('_', ' ').replace('-', ' ').title()
                caption_text = f"Figure: {clean_name}"

                # Add centered caption styled as 'Caption'
                caption_para = doc.add_paragraph(caption_text, style='Caption')
                caption_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
                caption_para.paragraph_format.space_after = Inches(0.3)

            doc.save(save_path)
            messagebox.showinfo("Success", f"Word document created successfully:\n{save_path}")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to generate document:\n{str(e)}")

if __name__ == "__main__":
    root = TkinterDnD.Tk()
    app = PhotoToWordApp(root)
    root.mainloop()