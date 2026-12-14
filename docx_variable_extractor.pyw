import os
import re
import csv
from datetime import datetime
import tkinter as tk
from tkinter import scrolledtext, filedialog
from docx import Document
from tkinterdnd2 import DND_FILES, TkinterDnD

# --- State Variables ---
docx_file_path = None
csv_file_path = None


def log_message(msg):
    """Appends a timestamped message to the diagnostic console."""
    timestamp = datetime.now().strftime("[%H:%M:%S]")
    console.config(state=tk.NORMAL)
    console.insert(tk.END, f"{timestamp} {msg}\n")
    console.see(tk.END)
    console.config(state=tk.DISABLED)


def extract_variables_from_docx(doc_path):
    """
    Extracts unique variables matching {variable_string} from paragraphs,
    tables, headers, and footers in a .docx file.
    """
    doc = Document(doc_path)
    pattern = re.compile(r'\{[A-Za-z0-9_ -]+\}')
    found_variables = set()

    def process_text(text):
        for match in pattern.findall(text):
            found_variables.add(match)

    # 1. Check body paragraphs
    for p in doc.paragraphs:
        process_text(p.text)

    # 2. Check tables
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    process_text(p.text)

    # 3. Check headers and footers
    for section in doc.sections:
        for header in [section.header, section.first_page_header, section.even_page_header]:
            if header and not header.is_linked_to_previous:
                for p in header.paragraphs:
                    process_text(p.text)
        for footer in [section.footer, section.first_page_footer, section.even_page_footer]:
            if footer and not footer.is_linked_to_previous:
                for p in footer.paragraphs:
                    process_text(p.text)

    return sorted(list(found_variables))


def update_csv_file(csv_path, new_variables):
    """
    Reads existing CSV file, merges new variables avoiding duplicates,
    and appends them to the CSV.
    """
    existing_vars = set()
    file_exists = os.path.exists(csv_path)

    # Read existing entries if file already exists
    if file_exists:
        with open(csv_path, mode='r', newline='', encoding='utf-8') as f:
            reader = csv.reader(f)
            for row in reader:
                if row:
                    existing_vars.add(row[0])

    # Append non-duplicate variables
    added_count = 0
    with open(csv_path, mode='a', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        
        # Write header if starting a new file or if file is empty
        if not file_exists or os.path.getsize(csv_path) == 0:
            writer.writerow(['Variable Tag'])

        for var in new_variables:
            if var not in existing_vars:
                writer.writerow([var])
                added_count += 1

    return added_count


def process_extraction():
    """Triggers variable extraction and CSV updating upon clicking Process."""
    global docx_file_path, csv_file_path

    # Step 1: Ensure DOCX file is loaded
    if not docx_file_path:
        log_message("WARNING: Missing source file. Please drag and drop a .docx file before processing.")
        return

    # Step 2: Prompt for CSV save location if no target CSV was dropped
    target_csv = csv_file_path
    if not target_csv:
        log_message("No target CSV attached. Prompting save dialog...")
        
        dir_name, file_name = os.path.split(docx_file_path)
        base_name, _ = os.path.splitext(file_name)
        default_csv_name = f"{base_name}_variables.csv"

        target_csv = filedialog.asksaveasfilename(
            initialdir=dir_name,
            initialfile=default_csv_name,
            title="Create or Select Target CSV File",
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")]
        )

        if not target_csv:
            log_message("CANCELLED: Processing aborted because no CSV file location was specified.")
            return

        csv_file_path = target_csv
        csv_label.config(text=f"Target CSV Loaded:\n{os.path.basename(target_csv)}", bg="#d1e7dd")
        log_message(f"Target CSV set to: {target_csv}")

    # Step 3: Run Extraction and File Update
    try:
        log_message(f"Reading document: {os.path.basename(docx_file_path)}...")
        variables = extract_variables_from_docx(docx_file_path)
        log_message(f"Found {len(variables)} unique variable(s) matching pattern.")

        if not variables:
            log_message("INFO: No variables found in document. CSV remains unchanged.")
            return

        added = update_csv_file(target_csv, variables)
        log_message(f"SUCCESS: Appended {added} new variable(s) to '{os.path.basename(target_csv)}'.")

    except Exception as e:
        log_message(f"ERROR: {str(e)}")


# --- Drag & Drop Event Handlers ---
def drop_docx(event):
    global docx_file_path
    path = event.data.strip('{}')
    if not path.lower().endswith('.docx'):
        log_message("ERROR: Dropped file is not a valid .docx file.")
        return

    docx_file_path = path
    docx_label.config(text=f"DOCX Loaded:\n{os.path.basename(path)}", bg="#d1e7dd")
    log_message(f"Loaded Word Document: {path}")


def drop_csv(event):
    global csv_file_path
    path = event.data.strip('{}')
    if not path.lower().endswith('.csv'):
        log_message("ERROR: Dropped file is not a valid .csv file.")
        return

    csv_file_path = path
    csv_label.config(text=f"Target CSV Loaded:\n{os.path.basename(path)}", bg="#d1e7dd")
    log_message(f"Loaded Target CSV File: {path}")


# --- UI Setup ---
root = TkinterDnD.Tk()
root.title("Word Variable Extractor & CSV Updater")
root.geometry("620x530")
root.minsize(550, 450)

# Top Container for Drag and Drop Zones
drop_frame = tk.Frame(root)
drop_frame.pack(fill=tk.X, padx=15, pady=(15, 5))

# 1. DOCX Drop Zone
docx_label = tk.Label(
    drop_frame,
    text="1. Drag & Drop .docx Here\n(Required)",
    font=("Helvetica", 10, "bold"),
    bg="#e8f0fe",
    fg="#1a73e8",
    relief="groove",
    bd=2,
    height=4,
    wraplength=220
)
docx_label.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))
docx_label.drop_target_register(DND_FILES)
docx_label.dnd_bind('<<Drop>>', drop_docx)

# 2. CSV Drop Zone
csv_label = tk.Label(
    drop_frame,
    text="2. Drag & Drop Target .csv Here\n(Optional)",
    font=("Helvetica", 10, "bold"),
    bg="#e6f4ea",
    fg="#137333",
    relief="groove",
    bd=2,
    height=4,
    wraplength=220
)
csv_label.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(5, 0))
csv_label.drop_target_register(DND_FILES)
csv_label.dnd_bind('<<Drop>>', drop_csv)

# Process Button Container
process_btn = tk.Button(
    root,
    text="Process Files & Extract Variables",
    font=("Helvetica", 11, "bold"),
    bg="#0b57d0",
    fg="white",
    activebackground="#0842a0",
    activeforeground="white",
    relief="raised",
    bd=2,
    command=process_extraction
)
process_btn.pack(fill=tk.X, padx=15, pady=10)

# Diagnostic Console Section
console_frame = tk.LabelFrame(
    root, 
    text="Diagnostic Console", 
    font=("Helvetica", 10, "bold"), 
    padx=10, 
    pady=10
)
console_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=(0, 15))

console = scrolledtext.ScrolledText(
    console_frame,
    wrap=tk.WORD,
    font=("Consolas", 9),
    bg="#1e1e1e",
    fg="#d4d4d4",
    state=tk.DISABLED
)
console.pack(fill=tk.BOTH, expand=True)

# Initial Log Message
log_message("Application initialized.")
log_message("Step 1: Drag & Drop a .docx document.")
log_message("Step 2 (Optional): Drag & Drop a target CSV file, or proceed to click Process to select/create one.")

if __name__ == "__main__":
    root.mainloop()