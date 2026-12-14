import os
import re
import time
import threading
import pandas as pd
import customtkinter as ctk
from tkinterdnd2 import TkinterDnD, DND_FILES
from tkinter import filedialog

# Optional dependencies for CAD parsing
try:
    import ezdxf
except ImportError:
    ezdxf = None

try:
    import win32com.client
    import pythoncom
    import pywintypes
except ImportError:
    win32com = None
    pythoncom = None
    pywintypes = None

# Set modern appearance theme
ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")


def clean_and_extract_vars(raw_text):
    """Normalizes AutoCAD escape codes and extracts all {variable} placeholders."""
    if not raw_text:
        return set()

    text = str(raw_text)

    # 1. Decode Unicode escapes \U+XXXX (e.g., \U+007B -> {, \U+007D -> })
    text = re.sub(r'\\U\+([0-9a-fA-F]{4})', lambda m: chr(int(m.group(1), 16)), text)

    # 2. Unescape escaped braces \{ and \} or \\{ and \\} -> { and }
    text = re.sub(r'\\+([{}])', r'\1', text)

    # 3. Strip MTEXT formatting commands
    text = re.sub(r'\\[fFhHwWcCqQaA][^;]*;', '', text)
    text = re.sub(r'\\[LloOkKpP]', '', text)
    text = re.sub(r'\\[~P]', ' ', text)

    extracted = set()

    # 4. Match any {content} block
    matches = re.findall(r"\{[^{}\r\n]+\}", text)

    for m in matches:
        content = m[1:-1].strip()

        if content.startswith('\\') or '|' in content or ';' in content:
            continue
            
        if re.match(r'^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$', content):
            continue

        if content:
            extracted.add(f"{{{content}}}")

    return extracted


class DWGVariableExtractorApp(ctk.CTk, TkinterDnD.DnDWrapper):
    def __init__(self):
        ctk.CTk.__init__(self)
        self.TkdndVersion = TkinterDnD._require(self)

        self.title("SWP3 CAD Text Variable Extractor")
        self.geometry("700x620")
        self.resizable(False, False)

        self.cad_path = None
        self.is_processing = False

        self.create_widgets()

    def create_widgets(self):
        title_label = ctk.CTkLabel(
            self, 
            text="Autodesk DWG/DXF Variable Extractor", 
            font=ctk.CTkFont(size=22, weight="bold")
        )
        title_label.pack(pady=(15, 2))

        subtitle_label = ctk.CTkLabel(
            self, 
            text="Extract {variable} placeholders from TEXT, MTEXT, Attributes & Dynamic Blocks.", 
            font=ctk.CTkFont(size=12)
        )
        subtitle_label.pack(pady=(0, 10))

        # CAD Drop Zone
        self.cad_frame = ctk.CTkFrame(self, corner_radius=12, border_width=2, border_color="#3B82F6")
        self.cad_frame.pack(fill="x", padx=25, pady=5, ipady=15)
        self.cad_frame.bind("<Button-1>", lambda e: self.select_cad_file())
        
        self.cad_label = ctk.CTkLabel(
            self.cad_frame, 
            text="📐 Drop CAD File (.dwg / .dxf) Here\nor click to select", 
            font=ctk.CTkFont(size=14)
        )
        self.cad_label.pack(expand=True)
        self.cad_label.bind("<Button-1>", lambda e: self.select_cad_file())
        
        self.cad_frame.drop_target_register(DND_FILES)
        self.cad_frame.dnd_bind('<<Drop>>', self.handle_cad_drop)

        # Extract Button
        self.extract_btn = ctk.CTkButton(
            self, 
            text="Extract Text Variables to CSV", 
            font=ctk.CTkFont(size=14, weight="bold"),
            height=40,
            corner_radius=8,
            command=self.start_extraction_thread
        )
        self.extract_btn.pack(fill="x", padx=25, pady=(10, 5))

        # Progress Bar
        self.progress_bar = ctk.CTkProgressBar(self, mode="indeterminate", height=8)
        self.progress_bar.pack(fill="x", padx=25, pady=5)
        self.progress_bar.set(0)

        # Log Console Box
        self.log_box = ctk.CTkTextbox(self, height=180, font=ctk.CTkFont(family="Consolas", size=11))
        self.log_box.pack(fill="x", padx=25, pady=5)
        self.log_box.configure(state="disabled")

        # Status Label
        self.status_label = ctk.CTkLabel(self, text="Ready", font=ctk.CTkFont(size=12))
        self.status_label.pack(pady=5)

    def log(self, message):
        def _append():
            self.log_box.configure(state="normal")
            self.log_box.insert("end", f"{message}\n")
            self.log_box.see("end")
            self.log_box.configure(state="disabled")
        self.after(0, _append)

    def clear_log(self):
        def _clear():
            self.log_box.configure(state="normal")
            self.log_box.delete("1.0", "end")
            self.log_box.configure(state="disabled")
        self.after(0, _clear)

    def clean_path(self, raw_path):
        return raw_path.strip("{}'\"")

    def handle_cad_drop(self, event):
        if self.is_processing:
            return
        path = self.clean_path(event.data)
        ext = os.path.splitext(path)[1].lower()
        if ext in ('.dwg', '.dxf'):
            self.cad_path = path
            self.cad_label.configure(text=f"✅ Loaded Drawing:\n{os.path.basename(path)}")
            self.update_status("CAD drawing loaded successfully.", "green")
        else:
            self.update_status("Error: File must be a .dwg or .dxf file", "red")

    def select_cad_file(self):
        if self.is_processing:
            return
        file_path = filedialog.askopenfilename(
            filetypes=[("AutoCAD Files", "*.dwg *.dxf"), ("DWG files", "*.dwg"), ("DXF files", "*.dxf")]
        )
        if file_path:
            self.cad_path = file_path
            self.cad_label.configure(text=f"✅ Loaded Drawing:\n{os.path.basename(file_path)}")
            self.update_status("CAD drawing loaded successfully.", "green")

    def update_status(self, text, color="white"):
        self.status_label.configure(text=text)

    def start_extraction_thread(self):
        if not self.cad_path:
            self.update_status("Error: Please select a CAD file.", "red")
            return

        if self.is_processing:
            return

        self.clear_log()
        self.is_processing = True
        self.extract_btn.configure(state="disabled")
        self.progress_bar.start()
        self.update_status("Scanning CAD file...", "#3B82F6")

        threading.Thread(target=self.process_cad_file, daemon=True).start()

    def process_cad_file(self):
        try:
            extracted_vars = set()
            ext = os.path.splitext(self.cad_path)[1].lower()

            self.log(f"--- Starting Extraction: {os.path.basename(self.cad_path)} ---")

            if win32com and pythoncom:
                self.log("Attempting AutoCAD COM Automation...")
                com_vars = self.extract_from_autocad_com(self.cad_path)
                extracted_vars.update(com_vars)

            if ext == '.dxf' and not extracted_vars:
                self.log("Scanning DXF via ezdxf library...")
                extracted_vars.update(self.extract_from_ezdxf(self.cad_path))
            elif ext == '.dwg' and not win32com:
                self.log("⚠️ Warning: win32com module is missing!")

            if not extracted_vars:
                self.log("⚠️ Result: 0 variables matched the {variable} pattern.")
                self.after(0, lambda: self.finish_processing("No {variable} placeholders found in CAD drawing.", "yellow"))
                return

            rows = [[var, ""] for var in sorted(extracted_vars)]

            base_name = os.path.splitext(os.path.basename(self.cad_path))[0]
            output_filename = f"{base_name}_variables.csv"
            output_path = os.path.join(os.path.dirname(self.cad_path), output_filename)

            df = pd.DataFrame(rows)
            df.to_csv(output_path, index=False, header=False)

            self.log(f"✅ Extracted {len(rows)} variable(s) to {output_filename}")
            msg = f"Done! Extracted {len(rows)} variable(s) to CSV."
            self.after(0, lambda: self.finish_processing(msg, "green"))

        except Exception as e:
            err_msg = f"Error extracting CAD variables: {str(e)}"
            self.log(f"❌ Error: {str(e)}")
            self.after(0, lambda: self.finish_processing(err_msg, "red"))

    def finish_processing(self, status_msg, color):
        self.progress_bar.stop()
        self.progress_bar.set(0)
        self.extract_btn.configure(state="normal")
        self.is_processing = False
        self.update_status(status_msg, color)

    def extract_from_autocad_com(self, file_path):
        extracted = set()
        pythoncom.CoInitialize()

        acad = None
        doc = None
        was_opened = False
        was_started_by_script = False

        try:
            try:
                acad = win32com.client.GetActiveObject("AutoCAD.Application")
                self.log("Connected to running AutoCAD session.")
            except Exception:
                self.log("Launching background AutoCAD instance...")
                acad = win32com.client.Dispatch("AutoCAD.Application")
                was_started_by_script = True
                time.sleep(3.0)

            abs_path = os.path.abspath(file_path)

            try:
                for open_doc in acad.Documents:
                    if os.path.normpath(open_doc.FullName).lower() == os.path.normpath(abs_path).lower():
                        doc = open_doc
                        self.log("Drawing is already open in AutoCAD.")
                        break
            except Exception:
                pass

            if not doc:
                self.log("Opening drawing document...")
                doc = acad.Documents.Open(abs_path, True)
                was_opened = True
                time.sleep(2.0)

            scanned_count = 0

            def scan_entity(entity):
                nonlocal scanned_count
                scanned_count += 1
                try:
                    obj_name = entity.ObjectName
                except Exception:
                    return

                if obj_name in ("AcDbText", "AcDbMText", "AcDbMLeader"):
                    if hasattr(entity, 'TextString') and entity.TextString:
                        extracted.update(clean_and_extract_vars(entity.TextString))

                elif obj_name == "AcDbAttributeDefinition":
                    for attr in ('TagString', 'TextString', 'PromptString'):
                        val = getattr(entity, attr, '')
                        if val:
                            extracted.update(clean_and_extract_vars(val))

                elif obj_name == "AcDbAttribute":
                    for attr in ('TagString', 'TextString'):
                        val = getattr(entity, attr, '')
                        if val:
                            extracted.update(clean_and_extract_vars(val))

                elif obj_name == "AcDbBlockReference":
                    if hasattr(entity, 'HasAttributes') and entity.HasAttributes:
                        try:
                            for att in entity.GetAttributes():
                                for attr in ('TagString', 'TextString'):
                                    val = getattr(att, attr, '')
                                    if val:
                                        extracted.update(clean_and_extract_vars(val))
                        except Exception:
                            pass
                        try:
                            for att in entity.GetConstantAttributes():
                                for attr in ('TagString', 'TextString'):
                                    val = getattr(att, attr, '')
                                    if val:
                                        extracted.update(clean_and_extract_vars(val))
                        except Exception:
                            pass

                elif obj_name == "AcDbTable":
                    try:
                        for r in range(entity.Rows):
                            for c in range(entity.Columns):
                                cell_text = entity.GetText(r, c)
                                if cell_text:
                                    extracted.update(clean_and_extract_vars(cell_text))
                    except Exception:
                        pass

            def get_collection_safe(get_fn, max_retries=5, delay=1.0):
                for attempt in range(max_retries):
                    try:
                        col = get_fn()
                        _ = col.Count
                        return col
                    except Exception:
                        time.sleep(delay)
                return None

            # 1. Scan ModelSpace
            self.log("Scanning ModelSpace entities...")
            ms = get_collection_safe(lambda: doc.ModelSpace)
            if ms:
                for entity in ms:
                    try:
                        scan_entity(entity)
                    except Exception:
                        pass

            # 2. Scan Layout Sheets
            self.log("Scanning Layout/PaperSpace sheets...")
            layouts = get_collection_safe(lambda: doc.Layouts)
            if layouts:
                for layout in layouts:
                    try:
                        for entity in layout.Block:
                            scan_entity(entity)
                    except Exception:
                        pass

            self.log(f"Scanned {scanned_count} total entities. Found {len(extracted)} unique variable(s).")

        except Exception as e:
            self.log(f"COM Error: {str(e)}")
        finally:
            if doc and was_opened:
                try:
                    self.log("Closing drawing file...")
                    doc.Close(False)
                except Exception:
                    pass

            if acad and was_started_by_script:
                try:
                    self.log("Closing background AutoCAD instance...")
                    acad.Quit()
                except Exception:
                    pass

            doc = None
            acad = None
            pythoncom.CoUninitialize()

        return extracted

    def extract_from_ezdxf(self, file_path):
        extracted = set()
        if not ezdxf:
            return extracted

        try:
            doc = ezdxf.readfile(file_path)

            def process_ezdxf_entity(entity):
                dxftype = entity.dxftype()
                if dxftype in ("TEXT", "ATTRIB", "ATTDEF"):
                    if hasattr(entity.dxf, 'text'):
                        extracted.update(clean_and_extract_vars(entity.dxf.text))
                    if hasattr(entity.dxf, 'tag'):
                        extracted.update(clean_and_extract_vars(entity.dxf.tag))
                elif dxftype == "MTEXT":
                    text_content = getattr(entity, 'text', '') or getattr(entity.dxf, 'text', '')
                    extracted.update(clean_and_extract_vars(text_content))
                elif dxftype == "INSERT":
                    if hasattr(entity, 'attribs'):
                        for attrib in entity.attribs:
                            if hasattr(attrib.dxf, 'text'):
                                extracted.update(clean_and_extract_vars(attrib.dxf.text))

            for layout in [doc.modelspace()] + list(doc.paperspaces()):
                for entity in layout:
                    process_ezdxf_entity(entity)
        except Exception as e:
            self.log(f"ezdxf parsing error: {str(e)}")

        return extracted


if __name__ == "__main__":
    app = DWGVariableExtractorApp()
    app.mainloop()