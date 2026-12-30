import tkinter as tk
from tkinter import messagebox, filedialog
from tkinterdnd2 import TkinterDnD, DND_FILES
import pdfplumber
import pandas as pd
import threading
import os

class TableExtractorApp(TkinterDnD.Tk):
    def __init__(self):
        super().__init__()
        self.title("PDF to Excel Table Extractor")
        self.geometry("450x300")
        self.configure(bg="#f0f0f0")

        # Create the drag and drop zone
        self.drop_area = tk.Label(
            self, 
            text="Drag & Drop a PDF here\n\nto extract tables to Excel", 
            bg="#ffffff", 
            fg="#217346", # Excel Green
            font=("Arial", 14, "bold"),
            relief="groove",
            bd=2
        )
        self.drop_area.pack(fill=tk.BOTH, expand=True, padx=30, pady=30)

        # Register the drop zone
        self.drop_area.drop_target_register(DND_FILES)
        self.drop_area.dnd_bind('<<Drop>>', self.handle_drop)
        self.drop_area.bind('<Button-1>', self.browse_file)
        
        # Status text at the bottom
        self.status_var = tk.StringVar(value="Ready")
        self.status_label = tk.Label(
            self, 
            textvariable=self.status_var, 
            bg="#f0f0f0", 
            font=("Arial", 10, "italic")
        )
        self.status_label.pack(pady=(0, 20))

    def handle_drop(self, event):
        """Triggered when a file is dropped."""
        file_path = event.data.strip('{}')
        
        if file_path.lower().endswith('.pdf'):
            self.start_extraction(file_path)
        else:
            messagebox.showerror("Invalid File", "Please drop a valid .pdf file.")

    def browse_file(self, event=None):
        """Fallback for users who prefer to click and browse."""
        file_path = filedialog.askopenfilename(
            filetypes=[("PDF Files", "*.pdf")]
        )
        if file_path:
            self.start_extraction(file_path)

    def start_extraction(self, pdf_path):
        """Prepares the UI and launches the extraction thread."""
        filename = os.path.basename(pdf_path)
        self.status_var.set(f"Extracting tables from '{filename}'...")
        
        self.drop_area.config(state="disabled", cursor="watch")
        self.config(cursor="watch")

        # Run extraction in the background
        threading.Thread(target=self.extract, args=(pdf_path,), daemon=True).start()

    def extract(self, pdf_path):
        """The actual extraction logic running in the background."""
        excel_path = os.path.splitext(pdf_path)[0] + "_tables.xlsx"
        all_tables = []
        
        try:
            with pdfplumber.open(pdf_path) as pdf:
                for i, page in enumerate(pdf.pages):
                    tables = page.extract_tables()
                    for table in tables:
                        if not table:
                            continue
                            
                        # Try to use the first row as headers. If the table is 
                        # misaligned due to merged cells, fall back to a basic grid.
                        try:
                            if len(table) > 1:
                                df = pd.DataFrame(table[1:], columns=table[0])
                            else:
                                df = pd.DataFrame(table)
                        except Exception:
                            df = pd.DataFrame(table)
                            
                        all_tables.append((i + 1, df))

            # If no tables were found, alert the user
            if not all_tables:
                self.after(0, self.extraction_warning, "No tables found in this PDF.")
                return

            # Save everything to Excel
            with pd.ExcelWriter(excel_path) as writer:
                for index, (page_num, df) in enumerate(all_tables):
                    # Excel sheet names have a 31 character limit
                    sheet_name = f"Pg_{page_num}_Tbl_{index + 1}"
                    df.to_excel(writer, sheet_name=sheet_name[:31], index=False)
            
            # Update GUI from background thread safely
            self.after(0, self.extraction_success, excel_path, len(all_tables))

        except Exception as e:
            self.after(0, self.extraction_error, str(e))

    def extraction_success(self, excel_path, count):
        self.status_var.set(f"Success! Extracted {count} tables.")
        self.reset_ui()
        messagebox.showinfo("Success", f"Extracted {count} tables successfully and saved at:\n\n{excel_path}")

    def extraction_warning(self, msg):
        self.status_var.set("No tables found.")
        self.reset_ui()
        messagebox.showwarning("No Tables", msg)

    def extraction_error(self, error_msg):
        self.status_var.set("Extraction failed.")
        self.reset_ui()
        messagebox.showerror("Error", f"An error occurred:\n\n{error_msg}")

    def reset_ui(self):
        self.drop_area.config(state="normal", cursor="arrow")
        self.config(cursor="arrow")

if __name__ == "__main__":
    app = TableExtractorApp()
    app.mainloop()
