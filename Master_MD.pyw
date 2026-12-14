import pdfplumber
import os
import tkinter as tk
from tkinter import messagebox, filedialog, ttk
from tkinterdnd2 import DND_FILES, TkinterDnD
import threading
import time
from datetime import datetime
import tempfile
import shutil
import numpy as np

# --- Microsoft Office & OCR Extractor Imports ---
import docx
import openpyxl
from pptx import Presentation
from rapidocr import RapidOCR
from PIL import Image

# ---------------------------------------------------------------------------
# Global App State Variables
# ---------------------------------------------------------------------------
CURRENT_PATH = None       
TOTAL_DOC_PAGES = 0       
IS_DIR_MODE = False       
CRAWLED_FILES = []        
OCR_ENGINE = None  # Lazily loaded to prevent UI freezes on startup

# Added image extensions for OCR support
SUPPORTED_OFFICE_EXTS = ('.pdf', '.txt', '.docx', '.xlsx', '.pptx', '.png', '.jpg', '.jpeg')

def get_ocr_reader():
    """Lazily initializes the RapidOCR engine to save memory until needed."""
    global OCR_ENGINE
    if OCR_ENGINE is None:
        OCR_ENGINE = RapidOCR()
    return OCR_ENGINE

# ---------------------------------------------------------------------------
# Core Helper Extraction Logic
# ---------------------------------------------------------------------------

def bbox_contains_word(word, bbox, margin=2):
    """Return True if a word falls inside (or very close to) a table bbox."""
    x0, top, x1, bottom = bbox
    return (
        word['x0'] >= x0 - margin and
        word['x1'] <= x1 + margin and
        word['top'] >= top - margin and
        word['bottom'] <= bottom + margin
    )

def words_to_lines(words, line_tolerance=3):
    """Group extracted words into lines using their vertical midpoint."""
    if not words:
        return []

    words_sorted = sorted(words, key=lambda w: (round(w['top']), w['x0']))

    lines = []
    current_line = [words_sorted[0]]
    current_top = words_sorted[0]['top']

    for word in words_sorted[1:]:
        if abs(word['top'] - current_top) <= line_tolerance:
            current_line.append(word)
        else:
            lines.append(current_line)
            current_line = [word]
            current_top = word['top']

    lines.append(current_line)

    result = []
    for line in lines:
        line_sorted = sorted(line, key=lambda w: w['x0'])
        result.append(' '.join(w['text'] for w in line_sorted))

    return result

def extract_page(page, file_obj, page_num, use_ocr_fallback=False):
    """Extract one page — tables first, then surrounding text — writing directly to file. Falls back to OCR if empty."""
    file_obj.write(f"\n### Page {page_num}\n\n")

    try:
        tables = page.find_tables()
    except Exception:
        tables = []

    table_bboxes = []
    for table_obj in tables:
        try:
            bbox = table_obj.bbox
            table_bboxes.append(bbox)
            table_data = table_obj.extract()

            if not table_data:
                continue

            header = table_data[0]
            clean_header = [str(c).strip().replace('\n', ' ') if c else '' for c in header]
            file_obj.write("| " + " | ".join(clean_header) + " |\n")
            file_obj.write("| " + " | ".join(["---"] * len(clean_header)) + " |\n")

            for row in table_data[1:]:
                clean_row = [str(c).strip().replace('\n', ' ') if c else '' for c in row]
                clean_row = [cell.replace('|', '\\|') for cell in clean_row]
                file_obj.write("| " + " | ".join(clean_row) + " |\n")
            file_obj.write("\n")
        except Exception:
            file_obj.write("\n\n")

    has_extracted_text = False
    try:
        if table_bboxes:
            words = page.extract_words()
            non_table_words = [w for w in words if not any(bbox_contains_word(w, bbox) for bbox in table_bboxes)]
            lines = words_to_lines(non_table_words)
        else:
            raw_text = page.extract_text(x_tolerance=3, y_tolerance=3)
            lines = raw_text.splitlines() if raw_text else []

        for line in lines:
            stripped = line.strip()
            if stripped:
                file_obj.write(stripped + "\n")
                has_extracted_text = True

        if lines:
            file_obj.write("\n")

    except Exception:
        pass

    # OCR Fallback for scanned PDFs
    if use_ocr_fallback and not has_extracted_text:
        try:
            file_obj.write("*[OCR Fallback Triggered for Scanned Page]*\n\n")
            pil_image = page.to_image(resolution=300).original
            img_array = np.array(pil_image)
            engine = get_ocr_reader()
            
            result = engine(img_array)
            ocr_text = "\n".join(result.txts) if (result and result.txts) else ""
            
            if ocr_text.strip():
                file_obj.write(ocr_text.strip() + "\n\n")
            else:
                file_obj.write("*No text detected via OCR.*\n\n")
        except Exception as e:
            file_obj.write(f"*OCR Extraction Failed: {str(e)}*\n\n")

def get_file_metadata_markdown(file_path, relative_to=None):
    """Gathers standard OS file statistics and generates a structural Markdown description blocks."""
    try:
        stat_info = os.stat(file_path)
        size_bytes = stat_info.st_size
        
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size_bytes < 1024.0:
                break
            size_bytes /= 1024.0
        size_str = f"{size_bytes:.2f} {unit}"

        display_path = os.path.relpath(file_path, relative_to) if relative_to else file_path
        created_time = datetime.fromtimestamp(stat_info.st_ctime).strftime('%Y-%m-%d %H:%M:%S')
        modified_time = datetime.fromtimestamp(stat_info.st_mtime).strftime('%Y-%m-%d %H:%M:%S')

        md_fragment = (
            f"**File Name:** `{os.path.basename(file_path)}`\n"
            f"**Relative Path:** `{display_path}`\n"
            f"**Absolute Path:** `{os.path.abspath(file_path)}`\n"
            f"**File Size:** {size_str}\n"
            f"**System Creation Timestamp:** {created_time}\n"
            f"**Last Modified Timestamp:** {modified_time}\n\n"
        )
        return md_fragment
    except Exception as e:
        return f"**Error parsing metadata for target path:** `{file_path}` — *{str(e)}*\n\n"

# ---------------------------------------------------------------------------
# Office & Image Document Sub-Pipelines
# ---------------------------------------------------------------------------

def parse_docx_to_stream(file_path, stream_obj):
    doc = docx.Document(file_path)
    for element in doc.element.body:
        if element.tag.endswith('p'):
            p = docx.text.paragraph.Paragraph(element, doc)
            if p.text.strip():
                stream_obj.write(p.text.strip() + "\n\n")
        elif element.tag.endswith('tbl'):
            t = docx.table.Table(element, doc)
            if not t.rows:
                continue
            headers = [cell.text.strip().replace('\n', ' ') for cell in t.rows[0].cells]
            stream_obj.write("| " + " | ".join(headers) + " |\n")
            stream_obj.write("| " + " | ".join(["---"] * len(headers)) + " |\n")
            for row in t.rows[1:]:
                cells = [cell.text.strip().replace('\n', ' ').replace('|', '\\|') for cell in row.cells]
                stream_obj.write("| " + " | ".join(cells) + " |\n")
            stream_obj.write("\n")

def parse_xlsx_to_stream(file_path, stream_obj):
    wb = openpyxl.load_workbook(file_path, data_only=True, read_only=True)
    for sheet_name in wb.sheetnames:
        sheet = wb[sheet_name]
        stream_obj.write(f"### Sheet: {sheet_name}\n\n")
        
        rows = list(sheet.iter_rows(values_only=True))
        if not rows or all(all(cell is None for cell in row) for row in rows):
            stream_obj.write("*Empty Worksheet Sheet Data*\n\n")
            continue
            
        header = [str(c).strip().replace('\n', ' ') if c is not None else '' for c in rows[0]]
        stream_obj.write("| " + " | ".join(header) + " |\n")
        stream_obj.write("| " + " | ".join(["---"] * len(header)) + " |\n")
        
        for row in rows[1:]:
            if all(c is None for c in row):
                continue
            clean_row = [str(c).strip().replace('\n', ' ').replace('|', '\\|') if c is not None else '' for c in row]
            stream_obj.write("| " + " | ".join(clean_row) + " |\n")
        stream_obj.write("\n")

def parse_pptx_to_stream(file_path, stream_obj):
    prs = Presentation(file_path)
    for idx, slide in enumerate(prs.slides, start=1):
        stream_obj.write(f"### Slide {idx}\n\n")
        has_content = False
        for shape in slide.shapes:
            if hasattr(shape, "text") and shape.text.strip():
                stream_obj.write(shape.text.strip() + "\n\n")
                has_content = True
        if not has_content:
            stream_obj.write("*No selectable text placeholders on slide*\n\n")

def parse_image_to_stream(file_path, stream_obj):
    """Performs OCR on standard image files using RapidOCR."""
    try:
        engine = get_ocr_reader()
        result = engine(file_path)
        text = "\n".join(result.txts) if (result and result.txts) else ""
        
        if text.strip():
            stream_obj.write(f"```text\n{text.strip()}\n```\n\n")
        else:
            stream_obj.write("*No text detected in image.*\n\n")
    except Exception as e:
        stream_obj.write(f"*Error during image OCR: {str(e)}*\n\n")

# ---------------------------------------------------------------------------
# Pipeline Engine Callbacks
# ---------------------------------------------------------------------------

def extract_single_file_to_markdown(file_path, save_path, start_idx, end_idx, progress_var, progress_label, watchdog_dict, done_callback):
    try:
        ext = os.path.splitext(file_path)[1].lower()
        is_metadata_only = bool(metadata_only_var.get())
        use_ocr = bool(ocr_enable_var.get())

        with open(save_path, "w", encoding="utf-8") as f:
            if is_metadata_only:
                f.write(f"# Metadata Profile Summary: {os.path.basename(file_path)}\n")
                f.write(f"_Content indexing skipped via Metadata Isolation Check_\n\n---\n\n")
                f.write(get_file_metadata_markdown(file_path))
            else:
                f.write(f"# Document Context: {os.path.basename(file_path)}\n")
                f.write(f"**Source Path Target:** `{file_path}`\n\n---\n\n")
                
                watchdog_dict['last_active'] = time.time()
                progress_var.set(25)
                progress_label.config(text="Parsing structure content stream...")

                if ext == '.pdf':
                    total_to_process = (end_idx - start_idx) + 1
                    processed_count = 0
                    with pdfplumber.open(file_path) as pdf:
                        for i in range(start_idx, end_idx + 1):
                            watchdog_dict['last_active'] = time.time()
                            page = pdf.pages[i - 1] 
                            extract_page(page, f, i, use_ocr_fallback=use_ocr)
                            f.flush()
                            processed_count += 1
                            pct = int((processed_count / total_to_process) * 100)
                            progress_var.set(pct)
                            progress_label.config(text=f"Processing page {i} of {end_idx}…")
                            time.sleep(0.02)
                elif ext == '.txt':
                    with open(file_path, "r", encoding="utf-8", errors="replace") as txt_f:
                        f.write("```text\n" + txt_f.read() + "\n```\n")
                elif ext == '.docx':
                    parse_docx_to_stream(file_path, f)
                elif ext == '.xlsx':
                    parse_xlsx_to_stream(file_path, f)
                elif ext == '.pptx':
                    parse_pptx_to_stream(file_path, f)
                elif ext in ['.png', '.jpg', '.jpeg']:
                    parse_image_to_stream(file_path, f)

            progress_var.set(100)
            f.flush()

        watchdog_dict['is_running'] = False
        done_callback(True, save_path)
    except Exception as e:
        watchdog_dict['is_running'] = False
        done_callback(False, str(e))

def extract_directory_to_markdown(dir_path, save_path, files_to_process, progress_var, progress_label, watchdog_dict, done_callback):
    temp_dir = tempfile.mkdtemp()
    batch_size = 50
    generated_batches = []
    
    try:
        total_files = len(files_to_process)
        is_metadata_only = bool(metadata_only_var.get())
        use_ocr = bool(ocr_enable_var.get())
        
        batches = [files_to_process[i:i + batch_size] for i in range(0, total_files, batch_size)]
        total_batches = len(batches)
        global_processed_count = 0

        for batch_idx, batch_files in enumerate(batches, start=1):
            batch_file_path = os.path.join(temp_dir, f"batch_{batch_idx}.md")
            generated_batches.append(batch_file_path)
            
            with open(batch_file_path, "w", encoding="utf-8") as batch_f:
                if batch_idx == 1:
                    if is_metadata_only:
                        batch_f.write(f"# File Structure & Metadata Manifest: {os.path.basename(dir_path)}\n")
                    else:
                        batch_f.write(f"# Knowledge Directory Master Collection: {os.path.basename(dir_path)}\n")
                    batch_f.write(f"**Root Execution Directory Path:** `{dir_path}`\n\n")
                    
                    batch_f.write("## Table of Contents\n")
                    for f_path in files_to_process:
                        rel_path = os.path.relpath(f_path, dir_path)
                        anchor = rel_path.lower().replace(" ", "-").replace("/", "").replace("\\", "").replace(".", "")
                        batch_f.write(f"* [{rel_path}](#{anchor})\n")
                    batch_f.write("\n---\n\n")

                for file_path in batch_files:
                    global_processed_count += 1
                    watchdog_dict['last_active'] = time.time()
                    rel_path = os.path.relpath(file_path, dir_path)
                    ext = os.path.splitext(file_path)[1].lower()
                    
                    progress_label.config(text=f"Processing Batch [{batch_idx}/{total_batches}] - File [{global_processed_count}/{total_files}]: {rel_path}…")
                    pct = int((global_processed_count / total_files) * 100)
                    progress_var.set(pct)
                    
                    batch_f.write(f"## {rel_path}\n")
                    
                    if is_metadata_only:
                        batch_f.write(get_file_metadata_markdown(file_path, relative_to=dir_path))
                    else:
                        batch_f.write(f"*File Type Extension: {ext.upper()}*\n\n")
                        batch_f.write("### File Properties\n")
                        batch_f.write(get_file_metadata_markdown(file_path, relative_to=dir_path))
                        batch_f.write("### Extracted File Content\n\n")
                        try:
                            if ext == '.pdf':
                                with pdfplumber.open(file_path) as pdf:
                                    for page_num, page in enumerate(pdf.pages, start=1):
                                        extract_page(page, batch_f, page_num, use_ocr_fallback=use_ocr)
                            elif ext == '.txt':
                                with open(file_path, "r", encoding="utf-8", errors="replace") as txt_f:
                                    batch_f.write("```text\n" + txt_f.read() + "\n```\n\n")
                            elif ext == '.docx':
                                parse_docx_to_stream(file_path, batch_f)
                            elif ext == '.xlsx':
                                parse_xlsx_to_stream(file_path, batch_f)
                            elif ext == '.pptx':
                                parse_pptx_to_stream(file_path, batch_f)
                            elif ext in ['.png', '.jpg', '.jpeg']:
                                parse_image_to_stream(file_path, batch_f)
                        except Exception as sub_e:
                            batch_f.write(f"\n*Error extracting parsing data matrix stream: {sub_e}*\n\n")
                    
                    batch_f.write("\n---\n\n")
                    batch_f.flush()
                    time.sleep(0.01)

        progress_label.config(text="Consolidating all extracted markdown batch structures...")
        with open(save_path, "w", encoding="utf-8") as master_f:
            for b_file in generated_batches:
                with open(b_file, "r", encoding="utf-8") as chunk:
                    shutil.copyfileobj(chunk, master_f)
                master_f.write("\n") 

        watchdog_dict['is_running'] = False
        done_callback(True, save_path)
        
    except Exception as e:
        watchdog_dict['is_running'] = False
        done_callback(False, str(e))
    finally:
        try:
            shutil.rmtree(temp_dir)
        except Exception:
            pass

# ---------------------------------------------------------------------------
# UI Pipeline Actions
# ---------------------------------------------------------------------------

def load_path_metadata(target_path):
    global CURRENT_PATH, TOTAL_DOC_PAGES, IS_DIR_MODE, CRAWLED_FILES
    
    status_label.config(text="Analyzing dropped target parameters...", fg="blue")
    browse_btn.config(state="disabled")
    browse_dir_btn.config(state="disabled")
    convert_btn.config(state="disabled")

    if os.path.isdir(target_path):
        IS_DIR_MODE = True
        CURRENT_PATH = target_path
        
        def run_dir_analysis():
            global CRAWLED_FILES
            found_files = []
            for root_dir, _, files in os.walk(target_path):
                for file in files:
                    if file.lower().endswith(SUPPORTED_OFFICE_EXTS):
                        found_files.append(os.path.join(root_dir, file))
            CRAWLED_FILES = found_files
            root.after(0, lambda: finalize_ui_load(os.path.basename(target_path), len(CRAWLED_FILES)))
            
        threading.Thread(target=run_dir_analysis, daemon=True).start()
        
    elif target_path.lower().endswith(SUPPORTED_OFFICE_EXTS):
        IS_DIR_MODE = False
        CURRENT_PATH = target_path
        ext = os.path.splitext(target_path)[1].lower()
        
        if ext == '.pdf':
            def run_file_analysis():
                global TOTAL_DOC_PAGES
                try:
                    with pdfplumber.open(target_path) as pdf:
                        TOTAL_DOC_PAGES = len(pdf.pages)
                    root.after(0, lambda: finalize_ui_load(os.path.basename(target_path), None))
                except Exception as e:
                    root.after(0, lambda: messagebox.showerror("Error Reading PDF Structure", f"Could not parse element vectors:\n{e}"))
                    root.after(0, lambda: reset_ui_state())
            threading.Thread(target=run_file_analysis, daemon=True).start()
        else:
            TOTAL_DOC_PAGES = 0
            finalize_ui_load(os.path.basename(target_path), None)
    else:
        messagebox.showwarning("Unsupported Format Type", f"Select acceptable extension sets:\n{SUPPORTED_OFFICE_EXTS} or Folder directories.")
        reset_ui_state()

def reset_ui_state():
    status_label.config(text="Failed loading resource metadata targets.", fg="red")
    browse_btn.config(state="normal")
    browse_dir_btn.config(state="normal")

def on_toggle_metadata():
    if not IS_DIR_MODE and CURRENT_PATH and CURRENT_PATH.lower().endswith('.pdf'):
        if metadata_only_var.get():
            start_entry.config(state="disabled")
            end_entry.config(state="disabled")
            ocr_toggle.config(state="disabled")
        else:
            start_entry.config(state="normal")
            end_entry.config(state="normal")
            ocr_toggle.config(state="normal")

def finalize_ui_load(name_label, file_count=None):
    is_meta_toggled = bool(metadata_only_var.get())
    
    if IS_DIR_MODE:
        drop_label.config(text=f"Loaded Directory:\n{name_label}\n\n(Found {file_count} matching assets within branch arrays)")
        start_entry.config(state="disabled")
        end_entry.config(state="disabled")
    else:
        ext = os.path.splitext(CURRENT_PATH)[1].upper()
        if ext == '.PDF':
            drop_label.config(text=f"Loaded Document: {name_label}\n\n(Total Target Pages: {TOTAL_DOC_PAGES})")
            if is_meta_toggled:
                start_entry.config(state="disabled")
                end_entry.config(state="disabled")
            else:
                start_entry.config(state="normal")
                end_entry.config(state="normal")
            start_entry.delete(0, tk.END)
            start_entry.insert(0, "1")
            end_entry.delete(0, tk.END)
            end_entry.insert(0, str(TOTAL_DOC_PAGES))
        else:
            drop_label.config(text=f"Loaded Asset Format [{ext}]:\n{name_label}\n\n(Single File Data Stream Pipeline)")
            start_entry.config(state="disabled")
            end_entry.config(state="disabled")
    
    status_label.config(text="Target ready. Click Convert to export.", fg="green")
    browse_btn.config(state="normal")
    browse_dir_btn.config(state="normal")
    convert_btn.config(state="normal")

def run_export_pipeline():
    global CURRENT_PATH, TOTAL_DOC_PAGES, IS_DIR_MODE, CRAWLED_FILES
    
    if not CURRENT_PATH:
        messagebox.showwarning("No Target Selected", "Please select, drag, or drop a folder/asset first.")
        return

    is_metadata_only = bool(metadata_only_var.get())
    base_name = os.path.splitext(os.path.basename(CURRENT_PATH))[0]

    if IS_DIR_MODE:
        if not CRAWLED_FILES:
            messagebox.showwarning("Empty Target Matrix", "No convertible document structures match inside target folders.")
            return
        suffix = "Metadata_Manifest" if is_metadata_only else "Master_Summary"
        suggested_filename = f"{os.path.basename(CURRENT_PATH)}_{suffix}.md"
        default_dir = CURRENT_PATH
    else:
        ext = os.path.splitext(CURRENT_PATH)[1].lower()
        if ext == '.pdf' and not is_metadata_only:
            try:
                start_val = int(start_entry.get())
                end_val = int(end_entry.get())
            except ValueError:
                messagebox.showerror("Invalid Input Parameters", "Page indices must be whole integers.")
                return

            if start_val < 1 or end_val > TOTAL_DOC_PAGES or start_val > end_val:
                messagebox.showerror("Invalid Range Data", f"Enter a valid page context index range between 1 and {TOTAL_DOC_PAGES}.")
                return
            suggested_filename = f"{base_name}_pages_{start_val}_to_{end_val}.md"
        else:
            suffix = "metadata" if is_metadata_only else "extracted"
            suggested_filename = f"{base_name}_{suffix}.md"
            
        default_dir = os.path.dirname(CURRENT_PATH)
    
    save_path = filedialog.asksaveasfilename(
        defaultextension=".md",
        initialfile=suggested_filename,
        initialdir=default_dir,
        filetypes=[("Markdown files", "*.md"), ("All files", "*.*")],
        title="Choose Output Markdown Save Location",
    )
    
    if save_path:
        start_extraction(save_path)

def start_extraction(save_path):
    browse_btn.config(state="disabled")
    browse_dir_btn.config(state="disabled")
    convert_btn.config(state="disabled")
    start_entry.config(state="disabled")
    end_entry.config(state="disabled")
    metadata_toggle.config(state="disabled")
    ocr_toggle.config(state="disabled")
    
    watchdog_dict = {
        'last_active': time.time(),
        'is_running': True
    }

    def check_watchdog():
        if not watchdog_dict['is_running']:
            return 
        elapsed = time.time() - watchdog_dict['last_active']
        if elapsed > 20.0:
            status_label.config(text="⚠ STALLED / UNRESPONSIVE", fg="orange")
        else:
            status_label.config(text="Processing Structural Components...", fg="blue")
        root.after(1000, check_watchdog)

    def on_done(success, info):
        watchdog_dict['is_running'] = False
        browse_btn.config(state="normal")
        browse_dir_btn.config(state="normal")
        convert_btn.config(state="normal")
        metadata_toggle.config(state="normal")
        ocr_toggle.config(state="normal")
        
        if not IS_DIR_MODE and CURRENT_PATH.lower().endswith('.pdf') and not metadata_only_var.get():
            start_entry.config(state="normal")
            end_entry.config(state="normal")
            
        progress_var.set(0)
        progress_label.config(text="")
        
        if success:
            status_label.config(text="✓ Completed Successfully!", fg="green")
            messagebox.showinfo("Success", f"Compiled Markdown manifest structure saved to:\n{info}")
        else:
            status_label.config(text="Error occurred during operation", fg="red")
            messagebox.showerror("Compilation Error", f"Failed compilation execution pipeline:\n{info}")

    status_label.config(text="Processing Structural Matrix Configuration...", fg="blue")
    root.after(1000, check_watchdog)

    if IS_DIR_MODE:
        thread = threading.Thread(
            target=extract_directory_to_markdown,
            args=(CURRENT_PATH, save_path, CRAWLED_FILES, progress_var, progress_label, watchdog_dict, on_done),
            daemon=True,
        )
    else:
        start_val = int(start_entry.get()) if (start_entry.get().isdigit() and not metadata_only_var.get()) else 1
        end_val = int(end_entry.get()) if (end_entry.get().isdigit() and not metadata_only_var.get()) else 1
        thread = threading.Thread(
            target=extract_single_file_to_markdown,
            args=(CURRENT_PATH, save_path, start_val, end_val, progress_var, progress_label, watchdog_dict, on_done),
            daemon=True,
        )
    thread.start()

# ---------------------------------------------------------------------------
# Drop Hook Wrappers
# ---------------------------------------------------------------------------

def handle_drop(event):
    file_path = event.data
    if file_path.startswith('{') and file_path.endswith('}'):
        file_path = file_path[1:-1]
    load_path_metadata(file_path)

def browse_file():
    file_types = [
        ("All Supported Matrix Documents", "*.pdf *.docx *.xlsx *.pptx *.txt *.png *.jpg *.jpeg"),
        ("PDF files", "*.pdf"),
        ("Word documents", "*.docx"),
        ("Excel spreadsheets", "*.xlsx"),
        ("PowerPoint presentations", "*.pptx"),
        ("Images (OCR)", "*.png *.jpg *.jpeg"),
        ("Plain Text files", "*.txt"),
        ("All files", "*.*")
    ]
    file_path = filedialog.askopenfilename(filetypes=file_types, title="Select a File Asset to Load")
    if file_path:
        load_path_metadata(file_path)

def browse_directory():
    dir_path = filedialog.askdirectory(title="Select a Target Directory Folder to Crawl")
    if dir_path:
        load_path_metadata(dir_path)

# ---------------------------------------------------------------------------
# UI Setup Layout
# ---------------------------------------------------------------------------

root = TkinterDnD.Tk()
root.title("Universal Document & Metadata Matrix Compiler")
root.geometry("490x520")
root.resizable(False, False)

drop_label = tk.Label(
    root,
    text="Drag & Drop Document Asset Forms Here\n(PDF, TXT, DOCX, XLSX, PPTX, Images or folders)\n\nor choose an interactive file dialog picker from below.",
    padx=20, pady=20,
    relief="groove",
    borderwidth=2,
    wraplength=410,
    font=("Helvetica", 11),
    bg="#fcfcfc"
)
drop_label.pack(expand=True, fill='both', padx=20, pady=(20, 5))
drop_label.drop_target_register(DND_FILES)

range_frame = tk.Frame(root)
range_frame.pack(pady=4)

tk.Label(range_frame, text="Start Page:", font=("Helvetica", 10)).grid(row=0, column=0, padx=5)
start_entry = tk.Entry(range_frame, width=6, justify="center", state="disabled")
start_entry.grid(row=0, column=1, padx=5)

tk.Label(range_frame, text="End Page:", font=("Helvetica", 10)).grid(row=0, column=2, padx=5)
end_entry = tk.Entry(range_frame, width=6, justify="center", state="disabled")
end_entry.grid(row=0, column=3, padx=5)

# --- Metadata Isolation Mode Toggle UI Component ---
metadata_only_var = tk.IntVar(value=0)
metadata_toggle = tk.Checkbutton(
    root, 
    text="Metadata Only (Skip interior file structural content text extraction)",
    variable=metadata_only_var,
    command=on_toggle_metadata,
    font=("Helvetica", 9, "italic"),
    fg="#2c3e50"
)
metadata_toggle.pack()

# --- OCR Enable Toggle UI Component ---
ocr_enable_var = tk.IntVar(value=1)
ocr_toggle = tk.Checkbutton(
    root, 
    text="Enable OCR for Scanned PDFs and Images",
    variable=ocr_enable_var,
    font=("Helvetica", 9),
    fg="#004d99"
)
ocr_toggle.pack(pady=(0, 4))

status_label = tk.Label(root, text="Select/Drop a file or directory folder item asset.", font=("Helvetica", 10, "bold"), fg="gray")
status_label.pack(pady=2)

progress_var = tk.IntVar(value=0)
progress_bar = ttk.Progressbar(root, variable=progress_var, maximum=100, length=430)
progress_bar.pack(padx=20, pady=2)

progress_label = tk.Label(root, text="", font=("Helvetica", 9), fg="gray")
progress_label.pack()

btn_frame = tk.Frame(root)
btn_frame.pack(pady=(5, 15))

browse_btn = tk.Button(
    btn_frame,
    text="Browse File",
    command=browse_file,
    padx=6, pady=4,
    font=("Helvetica", 9),
)
browse_btn.grid(row=0, column=0, padx=5)

browse_dir_btn = tk.Button(
    btn_frame,
    text="Browse Folder",
    command=browse_directory,
    padx=6, pady=4,
    font=("Helvetica", 9),
)
browse_dir_btn.grid(row=0, column=1, padx=5)

convert_btn = tk.Button(
    btn_frame,
    text="Convert Matrix",
    command=run_export_pipeline,
    state="disabled",
    padx=10, pady=4,
    font=("Helvetica", 9, "bold"),
    fg="blue"
)
convert_btn.grid(row=0, column=2, padx=5)

drop_label.dnd_bind('<<Drop>>', handle_drop)

root.mainloop()