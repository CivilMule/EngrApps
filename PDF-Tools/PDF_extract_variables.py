import os
import re
import pandas as pd
import fitz  # PyMuPDF
import customtkinter as ctk
from tkinterdnd2 import TkinterDnD, DND_FILES
from tkinter import filedialog

# Set modern appearance theme
ctk.set_appearance_mode("System")  # Options: "System", "Dark", "Light"
ctk.set_default_color_theme("blue")


class PDFVariableExtractorApp(ctk.CTk, TkinterDnD.DnDWrapper):
    def __init__(self):
        # Initialize dual-inheritance for CustomTkinter + TkinterDnD
        ctk.CTk.__init__(self)
        self.TkdndVersion = TkinterDnD._require(self)

        # Window Configuration
        self.title("SWP3 PDF Variable Extractor")
        self.geometry("650x620")
        self.resizable(False, False)

        # File path states
        self.pdf_path = None
        self.csv_path = None

        # Build UI
        self.create_widgets()

    def create_widgets(self):
        # Title Label
        title_label = ctk.CTkLabel(
            self, 
            text="PDF Variable Extractor Tool", 
            font=ctk.CTkFont(size=22, weight="bold")
        )
        title_label.pack(pady=(20, 5))

        subtitle_label = ctk.CTkLabel(
            self, 
            text="Provide your PDF template and optional target CSV below.", 
            font=ctk.CTkFont(size=13)
        )
        subtitle_label.pack(pady=(0, 15))

        # PDF Drop Zone / Click to Select
        self.pdf_frame = ctk.CTkFrame(self, corner_radius=12, border_width=2, border_color="#3B82F6")
        self.pdf_frame.pack(fill="x", padx=30, pady=8, ipady=18)
        self.pdf_frame.bind("<Button-1>", lambda e: self.select_pdf_file())
        
        self.pdf_label = ctk.CTkLabel(
            self.pdf_frame, 
            text="📄 Drop PDF Template (.pdf) Here\nor click to select", 
            font=ctk.CTkFont(size=14)
        )
        self.pdf_label.pack(expand=True)
        self.pdf_label.bind("<Button-1>", lambda e: self.select_pdf_file())
        
        # Register DnD for PDF
        self.pdf_frame.drop_target_register(DND_FILES)
        self.pdf_frame.dnd_bind('<<Drop>>', self.handle_pdf_drop)

        # CSV Drop Zone / Click to Select (Optional)
        self.csv_frame = ctk.CTkFrame(self, corner_radius=12, border_width=2, border_color="#10B981")
        self.csv_frame.pack(fill="x", padx=30, pady=8, ipady=18)
        self.csv_frame.bind("<Button-1>", lambda e: self.select_csv_file())
        
        self.csv_label = ctk.CTkLabel(
            self.csv_frame, 
            text="📊 Drop Target CSV File (.csv) Here (Optional)\nor click to select / create new", 
            font=ctk.CTkFont(size=14)
        )
        self.csv_label.pack(expand=True)
        self.csv_label.bind("<Button-1>", lambda e: self.select_csv_file())
        
        # Register DnD for CSV
        self.csv_frame.drop_target_register(DND_FILES)
        self.csv_frame.dnd_bind('<<Drop>>', self.handle_csv_drop)

        # Extract Button
        self.extract_btn = ctk.CTkButton(
            self, 
            text="Extract Variables to CSV", 
            font=ctk.CTkFont(size=15, weight="bold"),
            height=45,
            corner_radius=8,
            command=self.process_pdf
        )
        self.extract_btn.pack(fill="x", padx=30, pady=(20, 10))

        # Status Label
        self.status_label = ctk.CTkLabel(
            self, 
            text="Ready", 
            font=ctk.CTkFont(size=12)
        )
        self.status_label.pack(pady=5)

    def clean_path(self, raw_path):
        """Cleans file path strings received from TkinterDnD."""
        return raw_path.strip("{}'\"")

    def handle_pdf_drop(self, event):
        path = self.clean_path(event.data)
        if path.lower().endswith('.pdf'):
            self.pdf_path = path
            self.pdf_label.configure(text=f"✅ Loaded Template:\n{os.path.basename(path)}")
            self.update_status("PDF template loaded successfully.", "green")
        else:
            self.update_status("Error: File must be a .pdf document", "red")

    def select_pdf_file(self):
        file_path = filedialog.askopenfilename(filetypes=[("PDF files", "*.pdf")])
        if file_path:
            self.pdf_path = file_path
            self.pdf_label.configure(text=f"✅ Loaded Template:\n{os.path.basename(file_path)}")
            self.update_status("PDF template loaded successfully.", "green")

    def handle_csv_drop(self, event):
        path = self.clean_path(event.data)
        if path.lower().endswith('.csv'):
            self.csv_path = path
            self.csv_label.configure(text=f"✅ Target CSV:\n{os.path.basename(path)}")
            self.update_status("Target CSV destination set successfully.", "green")
        else:
            self.update_status("Error: File must be a .csv document", "red")

    def select_csv_file(self):
        file_path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")]
        )
        if file_path:
            self.csv_path = file_path
            self.csv_label.configure(text=f"✅ Target CSV:\n{os.path.basename(file_path)}")
            self.update_status("Target CSV destination set successfully.", "green")

    def update_status(self, text, color="white"):
        self.status_label.configure(text=text)

    def process_pdf(self):
        if not self.pdf_path:
            self.update_status("Error: Please provide a PDF file.", "red")
            return

        try:
            doc = fitz.open(self.pdf_path)
            extracted_vars = set()
            field_defaults = {}

            # Regex pattern to match {variable_name} patterns
            pattern = re.compile(r"\{[^{}\s\n\r]+\}")

            for page in doc:
                # 1. Search in static page text
                text = page.get_text("text")
                matches = pattern.findall(text)
                for match in matches:
                    clean_name = match.strip("{}")
                    extracted_vars.add(clean_name)

                # 2. Search in interactive form fields (widgets)
                for widget in page.widgets():
                    w_name = widget.field_name or ""
                    w_val = str(widget.field_value) if widget.field_value is not None else ""

                    # Check field name
                    if w_name:
                        for match in pattern.findall(w_name):
                            extracted_vars.add(match.strip("{}"))
                        # If field name is plain text without brackets, track its name & current value
                        if re.match(r"^[a-zA-Z0-9_\-]+$", w_name):
                            field_defaults[w_name] = w_val

                    # Check field content
                    if w_val:
                        for match in pattern.findall(w_val):
                            extracted_vars.add(match.strip("{}"))

            doc.close()

            if not extracted_vars and not field_defaults:
                self.update_status("No variables or form fields found in document.", "yellow")
                return

            # Determine output CSV file path
            if self.csv_path:
                output_path = self.csv_path
            else:
                base_name = os.path.splitext(os.path.basename(self.pdf_path))[0]
                output_path = filedialog.asksaveasfilename(
                    defaultextension=".csv",
                    initialfile=f"{base_name}_variables.csv",
                    filetypes=[("CSV files", "*.csv")]
                )
                if not output_path:
                    self.update_status("Extraction cancelled: No save location chosen.", "yellow")
                    return

            # Read existing variables if the CSV already exists
            existing_vars = set()
            if os.path.exists(output_path):
                try:
                    # Read without headers, column 0 contains the variable key '{var}'
                    existing_df = pd.read_csv(output_path, header=None)
                    if not existing_df.empty:
                        existing_vars = set(existing_df[0].dropna().astype(str).str.strip())
                except pd.errors.EmptyDataError:
                    pass  # File exists but is empty

            # Build data rows, skipping variables already present in the existing CSV
            rows = []
            skipped_count = 0

            for var in sorted(extracted_vars):
                var_key = f"{{{var}}}"
                if var_key in existing_vars:
                    skipped_count += 1
                else:
                    default_val = field_defaults.get(var, "")
                    rows.append([var_key, default_val])
                    existing_vars.add(var_key)

            if not rows:
                self.update_status(f"All variables already exist in CSV. (Skipped {skipped_count})", "yellow")
                return

            # Append new rows to CSV (or write new file if it doesn't exist)
            df = pd.DataFrame(rows)
            df.to_csv(output_path, mode='a', index=False, header=False)

            self.update_status(
                f"Done! Appended {len(rows)} new variable(s).\n({skipped_count} existing skipped)", 
                "green"
            )

        except Exception as e:
            self.update_status(f"Error extracting variables: {str(e)}", "red")


if __name__ == "__main__":
    app = PDFVariableExtractorApp()
    app.mainloop()
