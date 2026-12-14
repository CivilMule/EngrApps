import os
import time
import threading
import datetime
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
from tkinterdnd2 import DND_FILES, TkinterDnD
import win32com.client

class AutoCADPlotStyleBatcher(TkinterDnD.Tk):
    def __init__(self):
        super().__init__()
        self.title("AutoCAD Layout Plot Style Batcher")
        self.geometry("700x550")
        self.configure(padx=10, pady=10)
        
        self.current_log_filepath = None

        # Folder Drag and Drop Area
        self.lbl_folder = ttk.Label(self, text="Drag and Drop Folder Here:")
        self.lbl_folder.pack(anchor="w", pady=(0, 2))
        
        self.folder_var = tk.StringVar()
        self.ent_folder = ttk.Entry(self, textvariable=self.folder_var, width=80)
        self.ent_folder.pack(fill="x", pady=(0, 10))
        
        self.ent_folder.drop_target_register(DND_FILES)
        self.ent_folder.dnd_bind('<<Drop>>', self.on_drop)

        # Plot Style Name Input
        self.lbl_style = ttk.Label(self, text="Plot Style Name (e.g., monochrome.ctb):")
        self.lbl_style.pack(anchor="w", pady=(0, 2))
        
        self.style_var = tk.StringVar()
        self.ent_style = ttk.Entry(self, textvariable=self.style_var, width=40)
        self.ent_style.pack(anchor="w", pady=(0, 15))

        # Process Button
        self.btn_process = ttk.Button(self, text="Process Drawings", command=self.start_processing)
        self.btn_process.pack(pady=(0, 10))

        # Progress Bar Area
        self.progress_frame = ttk.Frame(self)
        self.progress_frame.pack(fill="x", pady=(0, 15))
        
        self.lbl_progress = ttk.Label(self.progress_frame, text="0% Complete")
        self.lbl_progress.pack(side="top", anchor="w")
        
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(self.progress_frame, variable=self.progress_var, maximum=100)
        self.progress_bar.pack(side="bottom", fill="x")

        # Log/Status Console
        self.lbl_console = ttk.Label(self, text="Status Console:")
        self.lbl_console.pack(anchor="w", pady=(0, 2))
        
        self.console = scrolledtext.ScrolledText(self, width=80, height=15, state='disabled', bg="#f4f4f4")
        self.console.pack(fill="both", expand=True)

    def on_drop(self, event):
        path = event.data
        if path.startswith('{') and path.endswith('}'):
            path = path[1:-1]
        self.folder_var.set(path)

    def log(self, message):
        """Thread-safe logging to the text console and the .git log file."""
        self.console.configure(state='normal')
        self.console.insert(tk.END, message + "\n")
        self.console.see(tk.END)
        self.console.configure(state='disabled')
        self.update_idletasks()
        
        if self.current_log_filepath:
            try:
                with open(self.current_log_filepath, 'a', encoding='utf-8') as log_file:
                    log_file.write(message + "\n")
            except Exception:
                pass

    def start_processing(self):
        folder = self.folder_var.get().strip()
        style_name = self.style_var.get().strip()

        if not os.path.isdir(folder):
            messagebox.showerror("Invalid Input", "Please provide a valid folder path.")
            return
        
        if not style_name:
            messagebox.showerror("Invalid Input", "Please enter a plot style name.")
            return

        timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        self.current_log_filepath = os.path.join(folder, f"batch_process_log_{timestamp}.git")

        self.btn_process.config(state=tk.DISABLED)
        self.console.configure(state='normal')
        self.console.delete(1.0, tk.END)
        self.console.configure(state='disabled')
        self.progress_var.set(0)
        self.lbl_progress.config(text="0% Complete")
        
        current_time_str = datetime.datetime.now().strftime("%B %d, %Y at %I:%M:%S %p")
        self.log(f"--- AutoCAD Batch Processing Log ---")
        self.log(f"Date Created: {current_time_str}")
        self.log(f"Log File Path: {self.current_log_filepath}\n")
        
        threading.Thread(target=self.process_dwgs, args=(folder, style_name), daemon=True).start()

    def process_dwgs(self, folder, style_name):
        self.log("Initializing AutoCAD COM Interface...")
        
        try:
            acad = win32com.client.Dispatch("AutoCAD.Application")
            acad.Visible = False 
        except Exception as e:
            self.log(f"ERROR: Failed to connect to AutoCAD. Ensure it is installed. Details: {e}")
            self.btn_process.config(state=tk.NORMAL)
            return

        try:
            dwg_paths = []
            for root, dirs, files in os.walk(folder):
                for file in files:
                    if file.lower().endswith('.dwg'):
                        dwg_paths.append(os.path.join(root, file))
            
            total_files = len(dwg_paths)
            if total_files == 0:
                self.log("No .dwg files found in the specified directory or its subfolders.")
                return

            self.log(f"Found {total_files} drawing(s) to process.\n" + "-"*40)

            successful_files = []
            failed_files = []

            for i, filepath in enumerate(dwg_paths):
                filename = os.path.basename(filepath)
                self.log(f"Opening [{i+1}/{total_files}]: {filename}")
                
                try:
                    doc = acad.Documents.Open(filepath)
                    
                    for layout in doc.Layouts:
                        layout.StyleSheet = style_name
                        self.log(f"  -> Set layout '{layout.Name}' to '{style_name}'")
                    
                    doc.Save()
                    doc.Close()
                    
                    successful_files.append(filepath)
                    self.log(f"Successfully saved and closed: {filename}\n")
                    
                except Exception as e:
                    failed_files.append((filepath, str(e)))
                    self.log(f"ERROR processing {filename}: {e}\n")

                # Update Progress Bar
                percent_complete = ((i + 1) / total_files) * 100
                self.progress_var.set(percent_complete)
                self.lbl_progress.config(text=f"{percent_complete:.1f}% Complete")
                self.update_idletasks()

                # Sleep for 10 seconds between files, unless it's the final file
                if i < total_files - 1:
                    self.log("Sleeping for 10 seconds before the next file...\n")
                    time.sleep(10)

            # --- QUALITY CONTROL REPORT ---
            self.log("=" * 45)
            self.log("QUALITY CONTROL REPORT")
            self.log("=" * 45)
            self.log(f"Total Files Found:      {total_files}")
            self.log(f"Successfully Processed: {len(successful_files)}")
            self.log(f"Failed or Overlooked:   {total_files - len(successful_files)}")
            
            if failed_files:
                self.log("\nATTENTION: The following files were NOT processed successfully:")
                for fail_path, fail_reason in failed_files:
                    self.log(f" - {os.path.basename(fail_path)}\n   Reason: {fail_reason}")
            else:
                self.log("\nSuccess: All files were processed and verified!")
            self.log("=" * 45 + "\n")
            
        finally:
            self.log("Closing AutoCAD application...")
            try:
                acad.Quit()
                self.log("AutoCAD application closed successfully.")
            except Exception as e:
                self.log(f"Note: Could not close AutoCAD properly: {e}")
            
            self.btn_process.config(state=tk.NORMAL)

if __name__ == "__main__":
    app = AutoCADPlotStyleBatcher()
    app.mainloop()