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
ctk.set_appearance_mode("System")  # Options: "System", "Dark", "Light"
ctk.set_default_color_theme("blue")


def safe_com_call(func, max_retries=10, delay=1.0):
    """Retries COM calls if AutoCAD returns 'Call was rejected by callee' or is initializing."""
    for attempt in range(max_retries):
        try:
            return func()
        except pywintypes.com_error as e:
            if e.hresult == -2147418111 or "rejected by callee" in str(e).lower():
                time.sleep(delay)
                continue
            raise e
        except Exception as e:
            if "rejected by callee" in str(e).lower():
                time.sleep(delay)
                continue
            raise e
    return func()


class DWGVariableReplacerApp(ctk.CTk, TkinterDnD.DnDWrapper):
    def __init__(self):
        # Initialize dual-inheritance for CustomTkinter + TkinterDnD
        ctk.CTk.__init__(self)
        self.TkdndVersion = TkinterDnD._require(self)

        # Window Configuration
        self.title("SWP3 CAD Text Variable Replacer")
        self.geometry("650x570")
        self.resizable(False, False)

        # File paths state
        self.cad_path = None
        self.csv_path = None
        self.is_processing = False

        # Build UI
        self.create_widgets()

    def create_widgets(self):
        # Title Label
        title_label = ctk.CTkLabel(
            self, 
            text="Autodesk DWG/DXF Variable Replacer", 
            font=ctk.CTkFont(size=22, weight="bold")
        )
        title_label.pack(pady=(20, 5))

        subtitle_label = ctk.CTkLabel(
            self, 
            text="Drag & drop your CAD template (.dwg/.dxf) and CSV variables file below.", 
            font=ctk.CTkFont(size=13)
        )
        subtitle_label.pack(pady=(0, 15))

        # CAD Drop Zone / Click to Select
        self.cad_frame = ctk.CTkFrame(self, corner_radius=12, border_width=2, border_color="#3B82F6")
        self.cad_frame.pack(fill="x", padx=30, pady=8, ipady=15)
        self.cad_frame.bind("<Button-1>", lambda e: self.select_cad_file())
        
        self.cad_label = ctk.CTkLabel(
            self.cad_frame, 
            text="📐 Drop CAD File (.dwg / .dxf) Here\nor click to select", 
            font=ctk.CTkFont(size=14)
        )
        self.cad_label.pack(expand=True)
        self.cad_label.bind("<Button-1>", lambda e: self.select_cad_file())
        
        # Register DnD for CAD files
        self.cad_frame.drop_target_register(DND_FILES)
        self.cad_frame.dnd_bind('<<Drop>>', self.handle_cad_drop)

        # CSV Drop Zone / Click to Select
        self.csv_frame = ctk.CTkFrame(self, corner_radius=12, border_width=2, border_color="#10B981")
        self.csv_frame.pack(fill="x", padx=30, pady=8, ipady=15)
        self.csv_frame.bind("<Button-1>", lambda e: self.select_csv_file())

        self.csv_label = ctk.CTkLabel(
            self.csv_frame, 
            text="📊 Drop Variables File (.csv) Here\nor click to select", 
            font=ctk.CTkFont(size=14)
        )
        self.csv_label.pack(expand=True)
        self.csv_label.bind("<Button-1>", lambda e: self.select_csv_file())

        # Register DnD for CSV
        self.csv_frame.drop_target_register(DND_FILES)
        self.csv_frame.dnd_bind('<<Drop>>', self.handle_csv_drop)

        # Process Button
        self.process_btn = ctk.CTkButton(
            self, 
            text="Process CAD Drawing", 
            font=ctk.CTkFont(size=15, weight="bold"),
            height=45,
            corner_radius=8,
            command=self.start_processing_thread
        )
        self.process_btn.pack(fill="x", padx=30, pady=(20, 8))

        # Animated Progress Bar
        self.progress_bar = ctk.CTkProgressBar(self, mode="indeterminate", height=10)
        self.progress_bar.pack(fill="x", padx=30, pady=5)
        self.progress_bar.set(0)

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

    def handle_csv_drop(self, event):
        if self.is_processing:
            return
        path = self.clean_path(event.data)
        if path.lower().endswith('.csv'):
            self.csv_path = path
            self.csv_label.configure(text=f"✅ Loaded CSV Variables:\n{os.path.basename(path)}")
            self.update_status("CSV variables loaded successfully.", "green")
        else:
            self.update_status("Error: File must be a .csv file", "red")

    def select_csv_file(self):
        if self.is_processing:
            return
        file_path = filedialog.askopenfilename(filetypes=[("CSV files", "*.csv")])
        if file_path:
            self.csv_path = file_path
            self.csv_label.configure(text=f"✅ Loaded CSV Variables:\n{os.path.basename(file_path)}")
            self.update_status("CSV variables loaded successfully.", "green")

    def update_status(self, text, color="white"):
        self.status_label.configure(text=text)

    def start_processing_thread(self):
        """Spawns background thread to keep UI responsive and animated."""
        if not self.cad_path or not self.csv_path:
            self.update_status("Error: Please provide both a CAD file and a CSV file.", "red")
            return

        if self.is_processing:
            return

        # UI State Changes
        self.is_processing = True
        self.process_btn.configure(state="disabled")
        self.progress_bar.start()
        self.update_status("Launching AutoCAD & replacing variables... Please wait.", "#3B82F6")

        # Run worker thread
        threading.Thread(target=self.process_files, daemon=True).start()

    def process_files(self):
        try:
            # 1. Parse CSV replacements
            df = pd.read_csv(self.csv_path, header=None)
            replacements = {}
            for _, row in df.iterrows():
                var_name = str(row[0]).strip() if pd.notna(row[0]) else None
                var_value = str(row[1]).strip() if pd.notna(row[1]) else None

                if var_name and var_value != "":
                    clean_key = var_name.strip("{}")
                    bracketed_key = f"{{{clean_key}}}"
                    replacements[clean_key] = (bracketed_key, var_value)

            if not replacements:
                self.after(0, lambda: self.finish_processing("Error: No valid key-value pairs found in CSV.", "red"))
                return

            ext = os.path.splitext(self.cad_path)[1].lower()
            replaced_count = 0

            # Output path
            dir_name = os.path.dirname(self.cad_path)
            base_name = os.path.basename(self.cad_path)
            output_filename = f"Completed_{base_name}"
            output_path = os.path.join(dir_name, output_filename)

            # 2. Perform replacement via AutoCAD COM (DWG/DXF)
            if win32com and pythoncom:
                replaced_count = self.replace_via_autocad_com(self.cad_path, output_path, replacements)
            
            # 3. DXF Fallback via ezdxf if COM is not available
            elif ext == '.dxf' and ezdxf:
                replaced_count = self.replace_via_ezdxf(self.cad_path, output_path, replacements)
            else:
                self.after(0, lambda: self.finish_processing("Error: PyWin32 (AutoCAD COM) is required for .dwg processing.", "red"))
                return

            msg = f"Done! Replaced {replaced_count} TEXT/MTEXT instance(s).\nSaved to: {output_filename}"
            self.after(0, lambda: self.finish_processing(msg, "green"))

        except Exception as e:
            err_msg = f"Error processing CAD drawing: {str(e)}"
            self.after(0, lambda: self.finish_processing(err_msg, "red"))

    def finish_processing(self, status_msg, color):
        """Resets UI state on the main GUI thread."""
        self.progress_bar.stop()
        self.progress_bar.set(0)
        self.process_btn.configure(state="normal")
        self.is_processing = False
        self.update_status(status_msg, color)

    def replace_in_text_string(self, text_val, replacements):
        """Performs find-and-replace on raw AutoCAD TEXT/MTEXT string content."""
        if not text_val:
            return text_val, 0

        updated_text = str(text_val)
        sub_count = 0

        for clean_key, (bracketed_key, val) in replacements.items():
            # Search variants: \{var\}, \U+007Bvar\U+007D, and {var}
            escaped_key = f"\\{{{clean_key}\\}}"
            unicode_key_1 = f"\\U+007B{clean_key}\\U+007D"
            unicode_key_2 = f"\\U+007b{clean_key}\\U+007d"

            for target in (bracketed_key, escaped_key, unicode_key_1, unicode_key_2):
                if target in updated_text:
                    updated_text = updated_text.replace(target, val)
                    sub_count += 1

        return updated_text, sub_count

    def replace_via_autocad_com(self, input_path, output_path, replacements):
        """Launches AutoCAD, allows startup initialization, and executes replacements safely."""
        pythoncom.CoInitialize()

        acad = None
        doc = None
        total_replacements = 0

        try:
            # Step 1: Connect to active AutoCAD or launch a new instance
            try:
                acad = win32com.client.GetActiveObject("AutoCAD.Application")
            except Exception:
                acad = win32com.client.Dispatch("AutoCAD.Application")
                # Wait 5 seconds to let AutoCAD initialize its internal COM engine
                time.sleep(5)

            # Step 2: Safely attempt setting visibility (will not throw errors if restricted)
            try:
                acad.Visible = False
            except Exception:
                pass

            abs_input_path = os.path.abspath(input_path)
            abs_output_path = os.path.abspath(output_path)

            # Step 3: Open target drawing with retry wrapper
            doc = safe_com_call(lambda: acad.Documents.Open(abs_input_path))

            def process_entity(entity):
                nonlocal total_replacements
                try:
                    obj_name = entity.ObjectName
                except Exception:
                    return

                # STRICT FILTER: Only AcDbText (TEXT) and AcDbMText (MTEXT)
                if obj_name in ("AcDbText", "AcDbMText"):
                    try:
                        old_val = entity.TextString
                        new_val, count = self.replace_in_text_string(old_val, replacements)
                        if count > 0:
                            entity.TextString = new_val
                            entity.Update()
                            total_replacements += count
                    except Exception:
                        pass

            # 1. Process ModelSpace
            for entity in doc.ModelSpace:
                process_entity(entity)

            # 2. Process PaperSpace
            for entity in doc.PaperSpace:
                process_entity(entity)

            # 3. Process Block Definitions (Title Blocks & Embedded Blocks)
            for block in doc.Blocks:
                try:
                    for entity in block:
                        process_entity(entity)
                except Exception:
                    pass

            # Allow AutoCAD graphics engine to finish updating
            time.sleep(1.0)

            # Step 4: Save output drawing and close file
            safe_com_call(lambda: doc.SaveAs(abs_output_path))
            safe_com_call(lambda: doc.Close(False))

        except Exception as e:
            raise e
        finally:
            # Terminate background AutoCAD program safely
            if acad:
                try:
                    safe_com_call(lambda: acad.Quit())
                except Exception:
                    pass
            pythoncom.CoUninitialize()

        return total_replacements

    def replace_via_ezdxf(self, input_path, output_path, replacements):
        """Performs replacement on DXF drawings natively using ezdxf."""
        if not ezdxf:
            return 0

        doc = ezdxf.readfile(input_path)
        total_replacements = 0

        def process_entity(entity):
            nonlocal total_replacements
            if entity.dxftype() in ("TEXT", "MTEXT"):
                old_val = getattr(entity.dxf, 'text', '')
                new_val, count = self.replace_in_text_string(old_val, replacements)
                if count > 0:
                    entity.dxf.text = new_val
                    total_replacements += count

        for layout in [doc.modelspace()] + list(doc.paperspaces()):
            for entity in layout:
                process_entity(entity)

        for block in doc.blocks:
            for entity in block:
                process_entity(entity)

        doc.saveas(output_path)
        return total_replacements


if __name__ == "__main__":
    app = DWGVariableReplacerApp()
    app.mainloop()