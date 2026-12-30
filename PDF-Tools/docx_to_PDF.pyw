import os
import sys
import logging
import threading
from pathlib import Path
import customtkinter as ctk
from tkinter import filedialog, messagebox

# Fallback conversion support using win32com directly
try:
    import win32com.client
    HAS_WIN32COM = True
except ImportError:
    HAS_WIN32COM = False

# Fallback conversion support using docx2pdf
try:
    from docx2pdf import convert as docx2pdf_convert
    HAS_DOCX2PDF = True
except ImportError:
    HAS_DOCX2PDF = False

# ----------------------------------------------------------------------
# 1. VISUAL IDENTITY & COLOR PALETTE (WinUI 3 Fluent Aesthetic)[cite: 1]
# ----------------------------------------------------------------------
ctk.set_appearance_mode("System")  # System theme matching[cite: 1]
ctk.set_default_color_theme("blue")

COLOR_SURFACE_CARD = ("#FFFFFF", "#2D2D2D")      # Section containers[cite: 1]
COLOR_CARD_BORDER = ("#E5E5E5", "#3D3D3D")       # Card depth outline[cite: 1]
COLOR_ACCENT_PRIMARY = ("#0067C0", "#4CC2FF")    # Active elements[cite: 1]
COLOR_ACCENT_HOVER = ("#005A9E", "#47B1E8")      # Hover states[cite: 1]
COLOR_TEXT_PRIMARY = ("#1A1A1A", "#FFFFFF")      # Main headers[cite: 1]
COLOR_TEXT_SECONDARY = ("#5D5D5D", "#ADADAD")    # Metadata/captions[cite: 1]
COLOR_DIAG_SURFACE = ("#1E1E1E", "#0F0F0F")      # Diagnostic console canvas[cite: 1]
COLOR_DIAG_TEXT = "#CCCCCC"                       # Console log stream[cite: 1]
COLOR_DIAG_ACCENT = "#50E3C2"                     # Timestamps / Success[cite: 1]

# ----------------------------------------------------------------------
# 2. DIAGNOSTIC LOGGING HANDLER[cite: 1]
# ----------------------------------------------------------------------
class ConsoleLogHandler(logging.Handler):
    """Custom logging handler routing backend logs to GUI CTkTextbox[cite: 1]."""
    def __init__(self, text_widget: ctk.CTkTextbox):
        super().__init__()
        self.text_widget = text_widget

    def emit(self, record):
        msg = self.format(record)
        def append():
            self.text_widget.configure(state="normal")
            self.text_widget.insert("end", msg + "\n")
            self.text_widget.see("end")
            self.text_widget.configure(state="disabled")
        
        # Ensure thread-safe execution on main GUI loop[cite: 1]
        self.text_widget.after(0, append)


# ----------------------------------------------------------------------
# 3. MAIN APPLICATION CLASS
# ----------------------------------------------------------------------
class DocxToPdfApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        # Application Metadata & Window Configuration[cite: 1]
        self.title("Docx2PDF Converter — Professional Fluent Edition")
        self.geometry("950x700")
        self.minsize(800, 600)

        self.selected_file_path = None
        self.output_file_path = None

        # Setup Grid Blueprint (2 columns, 3 rows)[cite: 1]
        self.grid_columnconfigure(0, weight=1, uniform="group1")
        self.grid_columnconfigure(1, weight=1, uniform="group1")
        self.grid_rowconfigure(0, weight=0)  # Header
        self.grid_rowconfigure(1, weight=1)  # Main Workspace
        self.grid_rowconfigure(2, weight=0)  # Diagnostic Console[cite: 1]

        # Build UI Components
        self._build_header()
        self._build_left_panel()
        self._build_right_panel()
        self._build_diagnostic_console()

        logging.info("Docx2PDF Converter initialized successfully.")
        if not (HAS_WIN32COM or HAS_DOCX2PDF):
            logging.warning("Neither pywin32 nor docx2pdf are detected. Document conversion may fail.")

    # ------------------------------------------------------------------
    # HEADER BAR[cite: 1]
    # ------------------------------------------------------------------
    def _build_header(self):
        header_card = ctk.CTkFrame(
            self, 
            corner_radius=8, 
            fg_color=COLOR_SURFACE_CARD,
            border_width=1,
            border_color=COLOR_CARD_BORDER
        )
        header_card.grid(row=0, column=0, columnspan=2, sticky="ew", padx=16, pady=(16, 8))

        # Title & Subtitle[cite: 1]
        title_label = ctk.CTkLabel(
            header_card, 
            text="📄 Docx2PDF Studio", 
            font=("Segoe UI", 16, "bold"),
            text_color=COLOR_TEXT_PRIMARY
        )
        title_label.pack(side="left", padx=16, pady=10)

        # IPC Sync / Status Badge[cite: 1]
        self.status_badge = ctk.CTkLabel(
            header_card,
            text="● READY",
            font=("Segoe UI", 11, "bold"),
            text_color="#2EA043",  # Fluent Green[cite: 1]
            fg_color=("#EAEAEA", "#1E1E1E"),
            corner_radius=12,      # Pill shape[cite: 1]
            padx=10,
            pady=2
        )
        self.status_badge.pack(side="right", padx=16, pady=10)

    # ------------------------------------------------------------------
    # LEFT PANEL: File Selection & Controls[cite: 1]
    # ------------------------------------------------------------------
    def _build_left_panel(self):
        left_card = ctk.CTkFrame(
            self, 
            corner_radius=8, 
            fg_color=COLOR_SURFACE_CARD,
            border_width=1,
            border_color=COLOR_CARD_BORDER
        )
        left_card.grid(row=1, column=0, sticky="nsew", padx=(16, 8), pady=8)

        # Section Header[cite: 1]
        ctk.CTkLabel(
            left_card, 
            text="Input & Controls", 
            font=("Segoe UI", 14, "bold"),
            text_color=COLOR_TEXT_PRIMARY
        ).pack(anchor="w", padx=12, pady=(12, 6))

        # File Chooser Section
        self.file_path_entry = ctk.CTkEntry(
            left_card, 
            placeholder_text="No .docx file selected...", 
            corner_radius=4,
            height=35
        )
        self.file_path_entry.pack(fill="x", padx=12, pady=6)

        browse_btn = ctk.CTkButton(
            left_card, 
            text="Browse Word Document", 
            command=self._browse_file,
            fg_color=COLOR_ACCENT_PRIMARY,
            hover_color=COLOR_ACCENT_HOVER,
            corner_radius=4,
            height=32
        )
        browse_btn.pack(fill="x", padx=12, pady=6)

        # Drop Zone Card Accent[cite: 1]
        drop_zone = ctk.CTkFrame(
            left_card, 
            corner_radius=8, 
            fg_color=("#F9F9F9", "#242424"),
            border_width=1,
            border_color=COLOR_CARD_BORDER
        )
        drop_zone.pack(fill="both", expand=True, padx=12, pady=12)

        ctk.CTkLabel(
            drop_zone, 
            text="📥 Target File Region", 
            font=("Segoe UI", 12, "bold"),
            text_color=COLOR_TEXT_PRIMARY
        ).pack(expand=True, pady=(12, 2))

        ctk.CTkLabel(
            drop_zone, 
            text="Select a file above to prepare document\nconversion rendering process.", 
            font=("Segoe UI", 10),
            text_color=COLOR_TEXT_SECONDARY,
            justify="center"
        ).pack(expand=True, pady=(0, 12))

        # Convert Action Button[cite: 1]
        self.convert_btn = ctk.CTkButton(
            left_card, 
            text="Convert to PDF Now", 
            command=self._start_conversion_thread,
            fg_color="#107C41", # Word / PDF Green highlight
            hover_color="#0B5A2F",
            corner_radius=4,
            font=("Segoe UI", 13, "bold"),
            height=40
        )
        self.convert_btn.pack(fill="x", padx=12, pady=(6, 12))

    # ------------------------------------------------------------------
    # RIGHT PANEL: Document Inspection & Status[cite: 1]
    # ------------------------------------------------------------------
    def _build_right_panel(self):
        right_card = ctk.CTkFrame(
            self, 
            corner_radius=8, 
            fg_color=COLOR_SURFACE_CARD,
            border_width=1,
            border_color=COLOR_CARD_BORDER
        )
        right_card.grid(row=1, column=1, sticky="nsew", padx=(8, 16), pady=8)

        ctk.CTkLabel(
            right_card, 
            text="Document Metadata Workspace", 
            font=("Segoe UI", 14, "bold"),
            text_color=COLOR_TEXT_PRIMARY
        ).pack(anchor="w", padx=12, pady=(12, 6))

        # Document Info Table Container
        self.info_frame = ctk.CTkFrame(right_card, fg_color="transparent")
        self.info_frame.pack(fill="both", expand=True, padx=12, pady=6)

        self.lbl_file_name = self._add_info_row("Source File:", "None")
        self.lbl_file_size = self._add_info_row("File Size:", "0 KB")
        self.lbl_output_path = self._add_info_row("Target Output:", "Not defined")
        self.lbl_engine_status = self._add_info_row("Engine Active:", "Idle")

    def _add_info_row(self, label_text, default_value):
        row = ctk.CTkFrame(self.info_frame, fg_color="transparent")
        row.pack(fill="x", pady=4)
        
        lbl = ctk.CTkLabel(
            row, 
            text=label_text, 
            font=("Segoe UI", 11, "bold"), 
            text_color=COLOR_TEXT_SECONDARY,
            width=100, 
            anchor="w"
        )
        lbl.pack(side="left")

        val = ctk.CTkLabel(
            row, 
            text=default_value, 
            font=("Segoe UI", 11), 
            text_color=COLOR_TEXT_PRIMARY,
            anchor="w",
            wraplength=260
        )
        val.pack(side="left", fill="x", expand=True)
        return val

    # ------------------------------------------------------------------
    # BOTTOM PANEL: Integrated Diagnostic Console[cite: 1]
    # ------------------------------------------------------------------
    def _build_diagnostic_console(self):
        console_card = ctk.CTkFrame(
            self, 
            corner_radius=8, 
            fg_color=COLOR_DIAG_SURFACE
        )
        console_card.grid(row=2, column=0, columnspan=2, sticky="nsew", padx=16, pady=(8, 16))

        # Console Header Toolbar[cite: 1]
        header_frame = ctk.CTkFrame(console_card, fg_color="transparent")
        header_frame.pack(fill="x", padx=8, pady=(6, 2))

        lbl = ctk.CTkLabel(
            header_frame, 
            text="SYSTEM DIAGNOSTIC CONSOLE", 
            font=("Segoe UI", 10, "bold"), 
            text_color=COLOR_TEXT_SECONDARY
        )
        lbl.pack(side="left")

        # Action Buttons for Console[cite: 1]
        clear_btn = ctk.CTkButton(
            header_frame, 
            text="Clear", 
            width=60, 
            height=20, 
            font=("Segoe UI", 10),
            fg_color=("#E5E5E5", "#2D2D2D"),
            hover_color=("#CCCCCC", "#3D3D3D"),
            text_color=COLOR_TEXT_PRIMARY,
            command=self._clear_console
        )
        clear_btn.pack(side="right", padx=2)

        copy_btn = ctk.CTkButton(
            header_frame, 
            text="Copy Logs", 
            width=70, 
            height=20, 
            font=("Segoe UI", 10),
            fg_color=("#E5E5E5", "#2D2D2D"),
            hover_color=("#CCCCCC", "#3D3D3D"),
            text_color=COLOR_TEXT_PRIMARY,
            command=self._copy_console_logs
        )
        copy_btn.pack(side="right", padx=2)

        # Monospaced Log Text Box[cite: 1]
        self.log_box = ctk.CTkTextbox(
            console_card, 
            font=("Cascadia Code", 11), 
            fg_color="transparent", 
            text_color=COLOR_DIAG_TEXT,
            height=120,
            wrap="word"
        )
        self.log_box.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        self.log_box.configure(state="disabled")

        # Wire Up Logging Pipeline[cite: 1]
        handler = ConsoleLogHandler(self.log_box)
        handler.setFormatter(logging.Formatter("[%(asctime)s] [%(levelname)s] %(message)s", "%H:%M:%S"))
        logger = logging.getLogger()
        logger.setLevel(logging.INFO)
        logger.addHandler(handler)

    # ------------------------------------------------------------------
    # LOGIC & ASYNCHRONOUS WORKER ACTIONS[cite: 1]
    # ------------------------------------------------------------------
    def _browse_file(self):
        file_selected = filedialog.askopenfilename(
            title="Select Word Document",
            filetypes=[("Word Documents", "*.docx")]
        )
        if file_selected:
            self.selected_file_path = file_selected
            self.output_file_path = str(Path(file_selected).with_suffix(".pdf"))

            # Update GUI Fields
            self.file_path_entry.delete(0, "end")
            self.file_path_entry.insert(0, self.selected_file_path)

            file_size = os.path.getsize(self.selected_file_path) / 1024
            self.lbl_file_name.configure(text=Path(self.selected_file_path).name)
            self.lbl_file_size.configure(text=f"{file_size:.2f} KB")
            self.lbl_output_path.configure(text=Path(self.output_file_path).name)

            logging.info(f"Target selected: {self.selected_file_path}")

    def _update_sync_status(self, text, color):
        """Updates IPC/Status Indicator Badge[cite: 1]."""
        self.status_badge.configure(text=text, text_color=color)

    def _start_conversion_thread(self):
        """Dispatches conversion in a non-blocking background thread[cite: 1]."""
        if not self.selected_file_path or not os.path.exists(self.selected_file_path):
            messagebox.showwarning("No File Selected", "Please select a valid .docx file first.")
            logging.warning("Conversion attempt halted: Missing valid target file.")
            return

        self.convert_btn.configure(state="disabled")
        self._update_sync_status("● SYNCING", COLOR_ACCENT_PRIMARY)  # Sync status indicator[cite: 1]
        self.lbl_engine_status.configure(text="Converting...")

        # Asynchronous execution to preserve 60 FPS UI[cite: 1]
        threading.Thread(target=self._run_conversion, daemon=True).start()

    def _run_conversion(self):
        logging.info("Starting background PDF conversion pipeline...")
        success = False

        try:
            # Primary Engine Attempt: Direct Win32 COM (Most reliable on Windows)
            if HAS_WIN32COM:
                logging.info("Initializing Microsoft Word COM Engine...")
                word = win32com.client.Dispatch("Word.Application")
                word.Visible = False
                doc = word.Documents.Open(os.path.abspath(self.selected_file_path))
                # 17 = wdFormatPDF
                doc.SaveAs(os.path.abspath(self.output_file_path), FileFormat=17)
                doc.Close()
                word.Quit()
                success = True
            # Secondary Engine Attempt: docx2pdf
            elif HAS_DOCX2PDF:
                logging.info("Utilizing docx2pdf conversion engine...")
                docx2pdf_convert(self.selected_file_path, self.output_file_path)
                success = True
            else:
                logging.error("No valid Word-to-PDF conversion backend is available.")

        except Exception as e:
            logging.error(f"Conversion Engine Error: {str(e)}")

        # Sync back to Main Thread
        self.after(0, lambda: self._on_conversion_complete(success))

    def _on_conversion_complete(self, success):
        self.convert_btn.configure(state="normal")
        if success:
            logging.info(f"Successfully rendered: {self.output_file_path}")
            self.lbl_engine_status.configure(text="Complete ✅")
            self._update_sync_status("● READY", "#2EA043")
            messagebox.showinfo("Success", f"PDF rendered successfully!\nSaved to:\n{self.output_file_path}")
        else:
            logging.error("Document conversion pipeline failed.")
            self.lbl_engine_status.configure(text="Failed ❌")
            self._update_sync_status("● ERROR", "#D9381E")
            messagebox.showerror("Error", "Failed to convert document. Check Diagnostic Console for details.")

    def _clear_console(self):
        self.log_box.configure(state="normal")
        self.log_box.delete("1.0", "end")
        self.log_box.configure(state="disabled")

    def _copy_console_logs(self):
        self.clipboard_clear()
        self.clipboard_append(self.log_box.get("1.0", "end"))
        logging.info("Console logs copied to clipboard.")


if __name__ == "__main__":
    app = DocxToPdfApp()
    app.mainloop()
