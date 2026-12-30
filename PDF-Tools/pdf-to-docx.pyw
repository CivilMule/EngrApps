import tkinter as tk
from tkinter import messagebox, filedialog
from tkinterdnd2 import TkinterDnD, DND_FILES
import win32com.client
import pythoncom
import threading
import os

class WordAutomationApp(TkinterDnD.Tk):
    def __init__(self):
        super().__init__()
        self.title("MS Word PDF Converter")
        self.geometry("450x300")
        self.configure(bg="#f0f0f0")

        # Create the drag and drop zone
        self.drop_area = tk.Label(
            self, 
            text="Drag & Drop a PDF here\n\nto convert via Microsoft Word", 
            bg="#ffffff", 
            fg="#2b579a", # Word Blue
            font=("Arial", 14, "bold"),
            relief="groove",
            bd=2
        )
        self.drop_area.pack(fill=tk.BOTH, expand=True, padx=30, pady=30)

        # Register the drop zone
        self.drop_area.drop_target_register(DND_FILES)
        self.drop_area.dnd_bind('<<Drop>>', self.handle_drop)
        self.drop_area.bind('<Button-1>', self.browse_file)
        
        # Status text at the bottom
        self.status_var = tk.StringVar(value="Ready")
        self.status_label = tk.Label(
            self, 
            textvariable=self.status_var, 
            bg="#f0f0f0", 
            font=("Arial", 10, "italic")
        )
        self.status_label.pack(pady=(0, 20))

    def handle_drop(self, event):
        """Triggered when a file is dropped."""
        file_path = event.data.strip('{}')
        
        if file_path.lower().endswith('.pdf'):
            self.start_conversion(file_path)
        else:
            messagebox.showerror("Invalid File", "Please drop a valid .pdf file.")

    def browse_file(self, event=None):
        """Fallback for users who prefer to click and browse."""
        file_path = filedialog.askopenfilename(
            filetypes=[("PDF Files", "*.pdf")]
        )
        if file_path:
            self.start_conversion(file_path)

    def start_conversion(self, pdf_path):
        """Prepares the UI and launches the conversion thread."""
        filename = os.path.basename(pdf_path)
        self.status_var.set(f"Opening Word to convert '{filename}'...")
        
        self.drop_area.config(state="disabled", cursor="watch")
        self.config(cursor="watch")

        # Run conversion in the background
        threading.Thread(target=self.convert_with_word, args=(pdf_path,), daemon=True).start()

    # ---> THIS METHOD MUST BE INDENTED TO STAY INSIDE THE CLASS <---
    def convert_with_word(self, pdf_file):
        """The Microsoft Word automation logic running in the background."""
        pythoncom.CoInitialize()
        
        pdf_path = os.path.abspath(pdf_file)
        docx_path = os.path.splitext(pdf_path)[0] + ".docx"
        
        word = None
        doc = None  # Initialize doc so it can be accessed in the finally block
        try:
            word = win32com.client.Dispatch("Word.Application")
            word.Visible = False
            word.DisplayAlerts = 0  # Suppress all Word popup warnings/alerts
            
            # Open PDF using positional arguments to avoid win32com kwarg errors
            # Argument 2 is 'ConfirmConversions'
            doc = word.Documents.Open(pdf_path, False)
            
            # Save modern DOCX format using SaveAs2
            # Argument 2 is 'FileFormat' (16 = wdFormatDocumentDefault)
            doc.SaveAs2(docx_path, 16)
            
            self.after(0, self.conversion_success, docx_path)

        except Exception as e:
            self.after(0, self.conversion_error, str(e))
            
        finally:
            # 1. Safely close the document without saving changes back to the PDF
            if doc:
                try:
                    # 0 = wdDoNotSaveChanges
                    doc.Close(0) 
                except:
                    pass
                    
            # 2. Safely quit Word without saving any pending modifications
            if word:
                try:
                    # 0 = wdDoNotSaveChanges
                    word.Quit(0) 
                except:
                    pass
            pythoncom.CoUninitialize()

    def conversion_success(self, docx_path):
        self.status_var.set("Success! Conversion complete.")
        self.reset_ui()
        messagebox.showinfo("Success", f"Converted using MS Word and saved at:\n\n{docx_path}")

    def conversion_error(self, error_msg):
        self.status_var.set("Conversion failed.")
        self.reset_ui()
        messagebox.showerror("Error", f"An error occurred during Word automation:\n\n{error_msg}")

    def reset_ui(self):
        self.drop_area.config(state="normal", cursor="arrow")
        self.config(cursor="arrow")

if __name__ == "__main__":
    app = WordAutomationApp()
    app.mainloop()
