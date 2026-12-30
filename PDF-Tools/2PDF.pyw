import os
import sys
import threading
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox
from tkinterdnd2 import DND_FILES, TkinterDnD

# ReportLab imports for plain text / ascii / markdown / json / rtf conversion
from reportlab.lib.pagesizes import letter, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer
from reportlab.lib.units import inch


# Optional win32com import for MS Office tools on Windows
try:
    import win32com.client
    HAS_WIN32COM = True
except ImportError:
    HAS_WIN32COM = False


class DragDropPdfConverter(TkinterDnD.Tk):
    def __init__(self):
        super().__init__()

        self.title("Universal Drag & Drop PDF Converter")
        self.geometry("500x350")
        self.resizable(False, False)

        # Style Configuration
        style = ttk.Style(self)
        style.theme_use("clam")

        # Main Drop Zone Container
        self.drop_frame = tk.Frame(
            self, 
            bg="#EBF3FA", 
            highlightbackground="#4A90E2", 
            highlightthickness=2, 
            relief="groove"
        )
        self.drop_frame.pack(fill="both", expand=True, padx=20, pady=20)

        # UI Labels
        self.icon_label = tk.Label(
            self.drop_frame, 
            text="📄 ➔ 📕", 
            font=("Segoe UI", 32), 
            bg="#EBF3FA", 
            fg="#4A90E2"
        )
        self.icon_label.pack(pady=(40, 10))

        self.info_label = tk.Label(
            self.drop_frame, 
            text="Drag & Drop any file here to convert to PDF", 
            font=("Segoe UI", 12, "bold"), 
            bg="#EBF3FA", 
            fg="#2C3E50"
        )
        self.info_label.pack(pady=5)

        self.sub_label = tk.Label(
            self.drop_frame, 
            text="Supports Word, Excel, PowerPoint, TXT, MD, JSON, RTF, Code files", 
            font=("Segoe UI", 9), 
            bg="#EBF3FA", 
            fg="#7F8C8D"
        )
        self.sub_label.pack(pady=5)

        self.status_label = tk.Label(
            self.drop_frame, 
            text="Ready", 
            font=("Segoe UI", 10, "italic"), 
            bg="#EBF3FA", 
            fg="#27AE60"
        )
        self.status_label.pack(side="bottom", pady=15)

        # Register Drag and Drop Target
        self.drop_frame.drop_target_register(DND_FILES)
        self.drop_frame.dnd_bind("<<Drop>>", self._handle_drop)

    def _handle_drop(self, event):
        # Extract file path from drop event (strips curly braces added by Tkinter on Windows)
        raw_path = event.data.strip()
        if raw_path.startswith("{") and raw_path.endswith("}"):
            raw_path = raw_path[1:-1]

        file_path = Path(raw_path)

        if not file_path.exists() or file_path.is_dir():
            messagebox.showerror("Error", "Please drop a valid file, not a directory.")
            return

        # Start conversion in a separate thread to keep UI responsive
        threading.Thread(target=self._process_conversion, args=(file_path,), daemon=True).start()

    def _process_conversion(self, input_path: Path):
        self._update_status(f"Converting {input_path.name}...", "#E67E22")
        output_pdf_path = input_path.with_suffix(".pdf")

        try:
            ext = input_path.suffix.lower()

            # 1. Handle Microsoft Office Formats
            if ext in [".docx", ".doc"]:
                self._convert_office_doc("Word.Application", input_path, output_pdf_path, format_code=17)
            elif ext in [".xlsx", ".xls"]:
                self._convert_office_doc("Excel.Application", input_path, output_pdf_path, format_code=0)
            elif ext in [".pptx", ".ppt"]:
                self._convert_office_doc("PowerPoint.Application", input_path, output_pdf_path, format_code=32)

            # 2. Handle Text / ASCII / Markdown / JSON / RTF and plain code formats
            else:
                self._convert_text_to_pdf(input_path, output_pdf_path)

            self._update_status(f"Done! Saved to {output_pdf_path.name}", "#27AE60")
            messagebox.showinfo("Success", f"File successfully converted!\n\nSaved to:\n{output_pdf_path}")

        except Exception as e:
            self._update_status("Conversion Failed", "#C0392B")
            messagebox.showerror("Error", f"Failed to convert file:\n{str(e)}")

    def _convert_office_doc(self, app_name, input_path, output_path, format_code):
        if not HAS_WIN32COM:
            raise Exception("`pywin32` is required for Office files. Run: pip install pywin32")

        abs_input = str(input_path.resolve())
        abs_output = str(output_path.resolve())

        com_app = win32com.client.Dispatch(app_name)
        com_app.Visible = False

        try:
            if "Word" in app_name:
                doc = com_app.Documents.Open(abs_input)
                doc.SaveAs(abs_output, FileFormat=format_code)
                doc.Close()
            elif "Excel" in app_name:
                wb = com_app.Workbooks.Open(abs_input)
                wb.ExportAsFixedFormat(0, abs_output)
                wb.Close(False)
            elif "PowerPoint" in app_name:
                pres = com_app.Presentations.Open(abs_input, WithWindow=False)
                pres.SaveAs(abs_output, FileFormat=format_code)
                pres.Close()
        finally:
            com_app.Quit()

    def _convert_text_to_pdf(self, input_path, output_path):
        """Converts text/ASCII files into a crisp PDF using raw canvas drawing.
        - Guarantees NO word wrapping or unwanted table formatting.
        - Fits 104+ characters in Portrait mode cleanly with precise typography.
        - Automatically paginates cleanly when text exceeds page height.
        """
        from reportlab.pdfgen import canvas
        from reportlab.lib.pagesizes import letter, landscape

        with open(input_path, "r", encoding="utf-8", errors="replace") as f:
            # Strip trailing carriage returns/spaces to keep line counts true
            raw_lines = [line.rstrip() for line in f.readlines()]

        # Find max character width of non-empty content
        content_lines = [line for line in raw_lines if line]
        max_line_len = max((len(line) for line in content_lines), default=0)

        # Page Dimensions & Margins
        margin = 18.0  # 0.25 inch margins
        
        # Decide orientation based on a strict 104-column threshold
        if max_line_len <= 104:
            pagesize = letter  # Portrait: 612pt x 792pt
            page_width, page_height = letter
            target_cols = 104
        else:
            pagesize = landscape(letter)  # Landscape: 792pt x 612pt
            page_width, page_height = landscape(letter)
            target_cols = max(max_line_len, 104)

        printable_width = page_width - (margin * 2)
        printable_height = page_height - (margin * 2)

        # Courier width ratio is exactly 0.60 * font_size
        font_size = printable_width / (target_cols * 0.60)
        leading = font_size * 1.18  # Exact vertical line spacing

        # Initialize Canvas
        c = canvas.Canvas(str(output_path), pagesize=pagesize)
        
        # Start top-left coordinate (PDF canvas Y zero starts at bottom)
        x_start = margin
        y_start = page_height - margin - font_size
        y_curr = y_start

        for line in raw_lines:
            # Page Break Check: create a new page when reaching the bottom margin
            if y_curr < margin:
                c.showPage()
                y_curr = y_start

            if line:
                # Use TextObject to draw literal text without HTML/XML parsing
                text_obj = c.beginText(x_start, y_curr)
                text_obj.setFont("Courier", font_size)
                text_obj.textLine(line)
                c.drawText(text_obj)

            y_curr -= leading

        c.save()

    def _update_status(self, text, color):
        self.after(0, lambda: self.status_label.configure(text=text, fg=color))


if __name__ == "__main__":
    app = DragDropPdfConverter()
    app.mainloop()
