import os
import re
import tempfile
import tkinter as tk
from tkinter import filedialog, messagebox
from docx import Document
import win32com.client

TEMPLATE_PATH = r"C:\Users\kparker\OneDrive - Larson Design Group\Repository\header_template.docx"

def sanitize_filename(filename):
    """Removes invalid file name characters for Windows OS."""
    return re.sub(r'[\\/*?:"<>|]', "", filename)

def replace_placeholder_in_paragraph(paragraph, placeholder, replacement):
    if placeholder in paragraph.text:
        for run in paragraph.runs:
            if placeholder in run.text:
                run.text = run.text.replace(placeholder, replacement)
        if placeholder in paragraph.text:
            paragraph.text = paragraph.text.replace(placeholder, replacement)

def generate_modified_doc(header_text):
    doc = Document(TEMPLATE_PATH)
    placeholder = "{header}"

    for paragraph in doc.paragraphs:
        replace_placeholder_in_paragraph(paragraph, placeholder, header_text)

    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    replace_placeholder_in_paragraph(paragraph, placeholder, header_text)

    for section in doc.sections:
        headers_footers = [
            section.header, section.first_page_header, section.even_page_header,
            section.footer, section.first_page_footer, section.even_page_footer
        ]
        for container in headers_footers:
            if container is not None:
                for paragraph in container.paragraphs:
                    replace_placeholder_in_paragraph(paragraph, placeholder, header_text)
                for table in container.tables:
                    for row in table.rows:
                        for cell in row.cells:
                            for paragraph in cell.paragraphs:
                                replace_placeholder_in_paragraph(paragraph, placeholder, header_text)
    return doc

def validate_inputs():
    header_text = entry.get().strip()
    if not header_text:
        messagebox.showwarning("Input Required", "Please enter header text before processing.")
        return None
    if not os.path.exists(TEMPLATE_PATH):
        messagebox.showerror("Error", f"Template file not found at:\n{TEMPLATE_PATH}")
        return None
    return header_text

def save_as_docx():
    header_text = validate_inputs()
    if not header_text:
        return

    default_name = sanitize_filename(header_text)

    save_path = filedialog.asksaveasfilename(
        initialfile=default_name,
        defaultextension=".docx",
        filetypes=[("Word Document", "*.docx")],
        title="Save Processed Document As DOCX"
    )
    if not save_path:
        return

    try:
        doc = generate_modified_doc(header_text)
        doc.save(save_path)
        messagebox.showinfo("Success", f"Document successfully created!\n\nSaved to: {save_path}")
    except Exception as e:
        messagebox.showerror("Error", f"An error occurred while saving DOCX:\n{str(e)}")

def convert_docx_to_pdf(docx_path, pdf_path):
    word = win32com.client.Dispatch("Word.Application")
    word.Visible = False
    try:
        doc = word.Documents.Open(os.path.abspath(docx_path))
        # FileFormat 17 corresponds to Microsoft Word PDF export format
        doc.SaveAs(os.path.abspath(pdf_path), FileFormat=17)
        doc.Close()
    finally:
    word.Quit()

def save_as_pdf():
    header_text = validate_inputs()
    if not header_text:
        return

    default_name = sanitize_filename(header_text)

    save_path = filedialog.asksaveasfilename(
        initialfile=default_name,
        defaultextension=".pdf",
        filetypes=[("PDF Document", "*.pdf")],
        title="Save Processed Document As PDF"
    )
    if not save_path:
        return

    temp_docx_path = os.path.join(tempfile.gettempdir(), "temp_header_export.docx")

    try:
        doc = generate_modified_doc(header_text)
        doc.save(temp_docx_path)
        
        convert_docx_to_pdf(temp_docx_path, save_path)
        
        messagebox.showinfo("Success", f"PDF successfully created!\n\nSaved to: {save_path}")
    except Exception as e:
        messagebox.showerror("Error", f"An error occurred while converting to PDF:\n{str(e)}")
    finally:
        if os.path.exists(temp_docx_path):
            try:
                os.remove(temp_docx_path)
            except OSError:
                pass

# UI Setup
root = tk.Tk()
root.title("Word Template Header Replacer")
root.geometry("440x170")
root.resizable(False, False)

label = tk.Label(root, text="Place Header:", font=("Segoe UI", 10, "bold"))
label.pack(pady=(15, 5))

entry = tk.Entry(root, width=45, font=("Segoe UI", 10))
entry.pack(pady=5)
entry.focus()

button_frame = tk.Frame(root)
button_frame.pack(pady=15)

docx_btn = tk.Button(
    button_frame, 
    text="Save as DOCX", 
    command=save_as_docx, 
    bg="#0078D4", 
    fg="white", 
    font=("Segoe UI", 9, "bold"),
    padx=10, 
    pady=4
)
docx_btn.pack(side=tk.LEFT, padx=5)

pdf_btn = tk.Button(
    button_frame, 
    text="Save as PDF", 
    command=save_as_pdf, 
    bg="#107C41", 
    fg="white", 
    font=("Segoe UI", 9, "bold"),
    padx=10, 
    pady=4
)
pdf_btn.pack(side=tk.LEFT, padx=5)

root.mainloop()
