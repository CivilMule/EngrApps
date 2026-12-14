import os
import pandas as pd
import openpyxl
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
        self.title("Excel Variable Replacer")
        self.geometry("650x550")
        self.resizable(False, False)

        # File paths state
        self.xlsx_path = None
        self.csv_path = None

        # Build UI
        self.create_widgets()

    def create_widgets(self):
        # Title Label
        title_label = ctk.CTkLabel(
            self, 
            text="Excel Automation Tool", 
            font=ctk.CTkFont(size=22, weight="bold")
        )
        title_label.pack(pady=(20, 5))

        subtitle_label = ctk.CTkLabel(
            self, 
            text="Drag and drop your XLSX template and variable CSV file below.", 
            font=ctk.CTkFont(size=13)
        )
        subtitle_label.pack(pady=(0, 20))

        # XLSX Drop Zone
        self.xlsx_frame = ctk.CTkFrame(self, corner_radius=12, border_width=2, border_color="#3B82F6")
        self.xlsx_frame.pack(fill="x", padx=30, pady=10, ipady=15)
        
        self.xlsx_label = ctk.CTkLabel(
            self.xlsx_frame, 
            text="📄 Drop Excel Template (.xlsx) Here\nor click to select", 
            font=ctk.CTkFont(size=14)
        )
        self.xlsx_label.pack(expand=True)
        
        # Register DnD for XLSX
        self.xlsx_frame.drop_target_register(DND_FILES)
        self.xlsx_frame.dnd_bind('<<Drop>>', self.handle_xlsx_drop)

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

    def handle_xlsx_drop(self, event):
        path = self.clean_path(event.data)
        if path.lower().endswith('.xlsx'):
            self.xlsx_path = path
            self.xlsx_label.configure(text=f"✅ Loaded Template:\n{os.path.basename(path)}")
            self.update_status("Template loaded successfully.", "green")
        else:
            self.update_status("Error: File must be an .xlsx document", "red")

    def handle_csv_drop(self, event):
        path = self.clean_path(event.data)
        if path.lower().endswith('.csv'):
            self.csv_path = path
            self.csv_label.configure(text=f"✅ Loaded CSV Variables:\n{os.path.basename(path)}")
            self.update_status("CSV variables loaded successfully.", "green")
        else:
            self.update_status("Error: File must be a .csv file", "red")

    def update_status(self, text, color="white"):
        self.status_label.configure(text=text, text_color=color)

    def process_files(self):
        if not self.xlsx_path or not self.csv_path:
            self.update_status("Error: Please provide both XLSX and CSV files.", "red")
            return

        try:
            # 1. Read CSV mappings with fallback encodings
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

            # 2. Open Excel Workbook
            wb = openpyxl.load_workbook(self.xlsx_path)

            # 3. Perform Find & Replace across all sheets and cells
            for sheet_name in wb.sheetnames:
                ws = wb[sheet_name]
                for row in ws.iter_rows():
                    for cell in row:
                        # Only check cells that contain text (skipping numbers/formulas/blanks)
                        if cell.value and isinstance(cell.value, str):
                            original_text = cell.value
                            new_text = original_text
                            
                            for key, val in replacements.items():
                                if key in new_text:
                                    new_text = new_text.replace(key, val)
                            
                            # Only write back if a change was made
                            if new_text != original_text:
                                cell.value = new_text

            # 4. Overwrite the existing original file
            wb.save(self.xlsx_path)

            self.update_status(f"Done! Successfully updated: {os.path.basename(self.xlsx_path)}", "green")

        except Exception as e:
            self.update_status(f"Error processing files: {str(e)}", "red")


if __name__ == "__main__":
    app = ModernDnDApp()
    app.mainloop()