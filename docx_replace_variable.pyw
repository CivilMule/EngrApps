import os
import pandas as pd
from docx import Document
import customtkinter as ctk
from tkinterdnd2 import TkinterDnD, DND_FILES

# Set modern Windows 11 Theme
ctk.set_appearance_mode("System")  # Options: "System", "Dark", "Light"
ctk.set_default_color_theme("blue")


class ModernDnDApp(ctk.CTk, TkinterDnD.DnDWrapper):
    def __init__(self):
        # Correct dual-inheritance initialization for CustomTkinter + TkinterDnD
        ctk.CTk.__init__(self)
        self.TkdndVersion = TkinterDnD._require(self)

        # Window Configuration
        self.title("SWP3 Document Variable Replacer")
        self.geometry("650x550")
        self.resizable(False, False)

        # File paths state
        self.docx_path = None
        self.csv_path = None

        # Build UI
        self.create_widgets()

    def create_widgets(self):
        # Title Label
        title_label = ctk.CTkLabel(
            self, 
            text="Document Automation Tool", 
            font=ctk.CTkFont(size=22, weight="bold")
        )
        title_label.pack(pady=(20, 5))

        subtitle_label = ctk.CTkLabel(
            self, 
            text="Drag and drop your DOCX template and variable CSV file below.", 
            font=ctk.CTkFont(size=13)
        )
        subtitle_label.pack(pady=(0, 20))

        # DOCX Drop Zone
        self.docx_frame = ctk.CTkFrame(self, corner_radius=12, border_width=2, border_color="#3B82F6")
        self.docx_frame.pack(fill="x", padx=30, pady=10, ipady=15)
        
        self.docx_label = ctk.CTkLabel(
            self.docx_frame, 
            text="📄 Drop Word Template (.docx) Here\nor click to select", 
            font=ctk.CTkFont(size=14)
        )
        self.docx_label.pack(expand=True)
        
        # Register DnD for DOCX
        self.docx_frame.drop_target_register(DND_FILES)
        self.docx_frame.dnd_bind('<<Drop>>', self.handle_docx_drop)

        # CSV Drop Zone
        self.csv_frame = ctk.CTkFrame(self, corner_radius=12, border_width=2, border_color="#10B981")
        self.csv_frame.pack(fill="x", padx=30, pady=10, ipady=15)

        self.csv_label = ctk.CTkLabel(
            self.csv_frame, 
            text="📊 Drop Variables File (.csv) Here\nor click to select", 
            font=ctk.CTkFont(size=14)
        )
        self.csv_label.pack(expand=True)

        # Register DnD for CSV
        self.csv_frame.drop_target_register(DND_FILES)
        self.csv_frame.dnd_bind('<<Drop>>', self.handle_csv_drop)

        # Process Button
        self.process_btn = ctk.CTkButton(
            self, 
            text="Process Document", 
            font=ctk.CTkFont(size=15, weight="bold"),
            height=45,
            corner_radius=8,
            command=self.process_files
        )
        self.process_btn.pack(fill="x", padx=30, pady=(25, 10))

        # Status Label
        self.status_label = ctk.CTkLabel(
            self, 
            text="Ready", 
            font=ctk.CTkFont(size=12)
        )
        self.status_label.pack(pady=5)

    def clean_path(self, raw_path):
        """Cleans file path strings received from TkinterDnD (removes brackets/quotes)."""
        return raw_path.strip("{}'\"")

    def handle_docx_drop(self, event):
        path = self.clean_path(event.data)
        if path.lower().endswith('.docx'):
            self.docx_path = path
            self.docx_label.configure(text=f"✅ Loaded Template:\n{os.path.basename(path)}")
            self.update_status("Template loaded successfully.", "green")
        else:
            self.update_status("Error: File must be a .docx document", "red")

    def handle_csv_drop(self, event):
        path = self.clean_path(event.data)
        if path.lower().endswith('.csv'):
            self.csv_path = path
            self.csv_label.configure(text=f"✅ Loaded CSV Variables:\n{os.path.basename(path)}")
            self.update_status("CSV variables loaded successfully.", "green")
        else:
            self.update_status("Error: File must be a .csv file", "red")

    def update_status(self, text, color="white"):
        self.status_label.configure(text=text)

    def process_files(self):
        if not self.docx_path or not self.csv_path:
            self.update_status("Error: Please provide both DOCX and CSV files.", "red")
            return

        try:
            # 1. Read CSV mappings with fallback encodings to support special characters (like °)
            encodings = ['utf-8-sig', 'utf-8', 'cp1252', 'latin1']
            df = None
            for enc in encodings:
                try:
                    df = pd.read_csv(self.csv_path, header=None, encoding=enc)
                    break
                except UnicodeDecodeError:
                    continue
            
            if df is None:
                raise Exception("Could not decode CSV file. Please save it as UTF-8.")
            
            replacements = {}
            for _, row in df.iterrows():
                var_name = str(row[0]).strip() if pd.notna(row[0]) else None
                var_value = str(row[1]).strip() if pd.notna(row[1]) else None

                # Rule: Only replace if a non-empty value exists
                if var_name and var_value and var_value != "":
                    if not var_name.startswith("{"):
                        var_name = f"{{{var_name}}}"
                    replacements[var_name] = var_value

            # 2. Open Word Document
            doc = Document(self.docx_path)

            def replace_text_in_paragraph(p):
                for key, val in replacements.items():
                    if key in p.text:
                        p.text = p.text.replace(key, val)

            # 3. Perform Find & Replace on Body Paragraphs
            for p in doc.paragraphs:
                replace_text_in_paragraph(p)

            # 4. Perform Find & Replace on Table Cells
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        for p in cell.paragraphs:
                            replace_text_in_paragraph(p)

            # 5. Overwrite the existing original file instead of creating a new one
            doc.save(self.docx_path)

            self.update_status(f"Done! Successfully updated: {os.path.basename(self.docx_path)}", "green")

        except Exception as e:
            self.update_status(f"Error processing files: {str(e)}", "red")


if __name__ == "__main__":
    app = ModernDnDApp()
    app.mainloop()