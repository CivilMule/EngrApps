import os
import pandas as pd
import fitz  # PyMuPDF
import customtkinter as ctk
from tkinterdnd2 import TkinterDnD, DND_FILES
from tkinter import filedialog


# Set modern appearance theme
ctk.set_appearance_mode("System")  # Options: "System", "Dark", "Light"
ctk.set_default_color_theme("blue")


class PDFVariableReplacerApp(ctk.CTk, TkinterDnD.DnDWrapper):
    def __init__(self):
        # Initialize dual-inheritance for CustomTkinter + TkinterDnD
        ctk.CTk.__init__(self)
        self.TkdndVersion = TkinterDnD._require(self)

        # Window Configuration
        self.title("SWP3 PDF Variable Replacer")
        self.geometry("680x750")
        self.resizable(False, False)

        # File paths state
        self.pdf_path = None
        self.csv_path = None

        # Build UI
        self.create_widgets()
        self.log_diagnostic("Application initialized. Ready for user input.")

    def create_widgets(self):
        # Title Label
        title_label = ctk.CTkLabel(
            self, 
            text="PDF Document Automation Tool", 
            font=ctk.CTkFont(size=22, weight="bold")
        )
        title_label.pack(pady=(15, 2))

        subtitle_label = ctk.CTkLabel(
            self, 
            text="Drag & drop your PDF template and variable CSV file below.", 
            font=ctk.CTkFont(size=13)
        )
        subtitle_label.pack(pady=(0, 15))

        # PDF Drop Zone / Click to Select
        self.pdf_frame = ctk.CTkFrame(self, corner_radius=12, border_width=2, border_color="#3B82F6")
        self.pdf_frame.pack(fill="x", padx=30, pady=8, ipady=10)
        self.pdf_frame.bind("<Button-1>", lambda e: self.select_pdf_file())
        
        self.pdf_label = ctk.CTkLabel(
            self.pdf_frame, 
            text="📄 Drop PDF Template (.pdf) Here\nor click to select", 
            font=ctk.CTkFont(size=13)
        )
        self.pdf_label.pack(expand=True)
        self.pdf_label.bind("<Button-1>", lambda e: self.select_pdf_file())
        
        # Register DnD for PDF
        self.pdf_frame.drop_target_register(DND_FILES)
        self.pdf_frame.dnd_bind('<<Drop>>', self.handle_pdf_drop)

        # CSV Drop Zone / Click to Select
        self.csv_frame = ctk.CTkFrame(self, corner_radius=12, border_width=2, border_color="#10B981")
        self.csv_frame.pack(fill="x", padx=30, pady=8, ipady=10)
        self.csv_frame.bind("<Button-1>", lambda e: self.select_csv_file())

        self.csv_label = ctk.CTkLabel(
            self.csv_frame, 
            text="📊 Drop Variables File (.csv) Here\nor click to select", 
            font=ctk.CTkFont(size=13)
        )
        self.csv_label.pack(expand=True)
        self.csv_label.bind("<Button-1>", lambda e: self.select_csv_file())

        # Register DnD for CSV
        self.csv_frame.drop_target_register(DND_FILES)
        self.csv_frame.dnd_bind('<<Drop>>', self.handle_csv_drop)

        # Process Button
        self.process_btn = ctk.CTkButton(
            self, 
            text="Process PDF Document", 
            font=ctk.CTkFont(size=15, weight="bold"),
            height=40,
            corner_radius=8,
            command=self.process_files
        )
        self.process_btn.pack(fill="x", padx=30, pady=(15, 5))

        # Status Label
        self.status_label = ctk.CTkLabel(
            self, 
            text="Status: Idle", 
            font=ctk.CTkFont(size=12, weight="bold")
        )
        self.status_label.pack(pady=2)

        # Diagnostic Console Section
        console_header = ctk.CTkLabel(
            self, 
            text="Diagnostic Console Logs", 
            font=ctk.CTkFont(size=12, weight="bold")
        )
        console_header.pack(anchor="w", padx=30, pady=(10, 2))

        self.console = ctk.CTkTextbox(
            self, 
            height=160, 
            font=ctk.CTkFont(family="Consolas", size=11),
            corner_radius=8
        )
        self.console.pack(fill="both", padx=30, pady=(0, 15), expand=True)

    def log_diagnostic(self, message):
        """Appends formatted messages to the diagnostic console UI."""
        self.console.configure(state="normal")
        self.console.insert("end", f"> {message}\n")
        self.console.see("end")
        self.console.configure(state="disabled")

    def clean_path(self, raw_path):
        """Cleans file path strings received from TkinterDnD."""
        return raw_path.strip("{}'\"")

    def handle_pdf_drop(self, event):
        path = self.clean_path(event.data)
        if path.lower().endswith('.pdf'):
            self.pdf_path = path
            self.pdf_label.configure(text=f"✅ Loaded Template:\n{os.path.basename(path)}")
            self.update_status("PDF template loaded.", "green")
            self.log_diagnostic(f"PDF Loaded: {path}")
        else:
            self.update_status("Error: File must be a .pdf document", "red")
            self.log_diagnostic("ERROR: Invalid PDF drop attempt.")

    def select_pdf_file(self):
        file_path = filedialog.askopenfilename(filetypes=[("PDF files", "*.pdf")])
        if file_path:
            self.pdf_path = file_path
            self.pdf_label.configure(text=f"✅ Loaded Template:\n{os.path.basename(file_path)}")
            self.update_status("PDF template loaded.", "green")
            self.log_diagnostic(f"PDF Selected: {file_path}")

    def handle_csv_drop(self, event):
        path = self.clean_path(event.data)
        if path.lower().endswith('.csv'):
            self.csv_path = path
            self.csv_label.configure(text=f"✅ Loaded CSV Variables:\n{os.path.basename(path)}")
            self.update_status("CSV variables loaded.", "green")
            self.log_diagnostic(f"CSV Loaded: {path}")
        else:
            self.update_status("Error: File must be a .csv file", "red")
            self.log_diagnostic("ERROR: Invalid CSV drop attempt.")

    def select_csv_file(self):
        file_path = filedialog.askopenfilename(filetypes=[("CSV files", "*.csv")])
        if file_path:
            self.csv_path = file_path
            self.csv_label.configure(text=f"✅ Loaded CSV Variables:\n{os.path.basename(file_path)}")
            self.update_status("CSV variables loaded.", "green")
            self.log_diagnostic(f"CSV Selected: {file_path}")

    def update_status(self, text, color="white"):
        self.status_label.configure(text=text, text_color=color)

    def process_files(self):
        if not self.pdf_path or not self.csv_path:
            self.update_status("Error: Please provide both PDF and CSV files.", "red")
            self.log_diagnostic("ERROR: Execution aborted. Missing PDF or CSV file.")
            return

        self.log_diagnostic("--- Starting PDF Variable Replacement ---")
        try:
            # 1. Parse CSV mappings with strict syntax enforcing `{variable}`
            self.log_diagnostic(f"Reading CSV file: {os.path.basename(self.csv_path)}")
            df = pd.read_csv(self.csv_path, header=None)
            
            replacements = {}
            for index, row in df.iterrows():
                raw_var = str(row[0]).strip() if pd.notna(row[0]) else None
                var_value = str(row[1]).strip() if pd.notna(row[1]) else ""

                if raw_var:
                    # Enforce {variable} structure strictly
                    if raw_var.startswith("{") and raw_var.endswith("}"):
                        bracketed_key = raw_var
                    else:
                        bracketed_key = f"{{{raw_var.strip('{}')}}}"

                    replacements[bracketed_key] = var_value
                    self.log_diagnostic(f" Mapping registered: '{bracketed_key}' -> '{var_value}'")

            if not replacements:
                self.update_status("Error: No valid key-value pairs found in CSV.", "red")
                self.log_diagnostic("ERROR: CSV contained no valid variable key-value pairs.")
                return

            self.log_diagnostic(f"Total replacements loaded: {len(replacements)}")

            # 2. Open PDF Document into Memory
            # Doing this prevents Windows from locking the file, allowing us to overwrite it later
            self.log_diagnostic(f"Opening PDF template: {os.path.basename(self.pdf_path)}")
            with open(self.pdf_path, "rb") as f:
                pdf_bytes = f.read()
            doc = fitz.open(stream=pdf_bytes, filetype="pdf")

            total_form_replacements = 0
            total_text_replacements = 0

            # 3. Iterate through pages
            for page_num, page in enumerate(doc, start=1):
                self.log_diagnostic(f"Processing Page {page_num}/{len(doc)}...")

                # --- A. PROCESS FILLABLE FORM FIELDS (WIDGETS) ---
                for widget in page.widgets():
                    w_name = widget.field_name or ""
                    w_val = str(widget.field_value) if widget.field_value is not None else ""
                    updated = False

                    for bracketed_key, replacement in replacements.items():
                        # Match 1: Field name strictly matches `{variable}`
                        if w_name == bracketed_key:
                            widget.field_value = replacement
                            updated = True
                            self.log_diagnostic(f" [Page {page_num}] Form field '{w_name}' updated.")
                            break

                        # Match 2: Text inside the text box strictly contains `{variable}`
                        if bracketed_key in w_val:
                            w_val = w_val.replace(bracketed_key, replacement)
                            widget.field_value = w_val
                            updated = True
                            self.log_diagnostic(f" [Page {page_num}] Placeholder in field '{w_name}' updated.")

                    if updated:
                        widget.update()
                        total_form_replacements += 1

                # --- B. PROCESS STATIC PAGE TEXT ---
                page_rotation = page.rotation
                text_rotation = (360 - page_rotation) % 360

                matches = []
                # Search strictly for the bracketed key `{variable}`
                for bracketed_key, replacement in replacements.items():
                    text_instances = page.search_for(bracketed_key)
                    for rect in text_instances:
                        matches.append((rect, replacement, bracketed_key))

                if matches:
                    # Clear original text
                    for rect, _, key_found in matches:
                        page.add_redact_annot(rect, fill=(1, 1, 1))
                        self.log_diagnostic(f" [Page {page_num}] Redacting target '{key_found}'.")
                    page.apply_redactions()

                    # Insert new value upright
                    for rect, val, _ in matches:
                        box_dim = min(rect.width, rect.height)
                        font_size = max(8, int(box_dim * 0.75)) if box_dim > 0 else 10

                        page.insert_textbox(
                            rect, 
                            val, 
                            fontsize=font_size,
                            rotate=text_rotation,
                            align=0
                        )
                        total_text_replacements += 1

            # --- CRITICAL FIX: Force NeedAppearances to True ---
            try:
                catalog_xref = doc.pdf_catalog()
                _, acroform_val = doc.xref_get_key(catalog_xref, "AcroForm")
                if acroform_val and acroform_val != "null":
                    if " 0 R" in acroform_val:
                        acroform_xref = int(acroform_val.split()[0])
                        doc.xref_set_key(acroform_xref, "NeedAppearances", "true")
            except Exception as e:
                self.log_diagnostic(f"Note: Could not explicitly set NeedAppearances flag: {e}")

            # 4. Save output PDF (Overwriting the original file)
            output_path = os.path.normpath(self.pdf_path)
            
            doc.save(output_path)
            doc.close()

            summary_msg = f"Done! Replaced {total_form_replacements} field(s) & {total_text_replacements} text match(es)."
            self.update_status(summary_msg, "green")
            self.log_diagnostic(f"SUCCESS: Saved over original file '{output_path}'")
            self.log_diagnostic("--- Task Completed Successfully ---")

        except Exception as e:
            self.update_status("Error processing PDF. Check console log.", "red")
            self.log_diagnostic(f"CRITICAL ERROR: {str(e)}")


if __name__ == "__main__":
    app = PDFVariableReplacerApp()
    app.mainloop()
