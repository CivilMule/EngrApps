import os
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from pathlib import Path
from tkinterdnd2 import DND_FILES, TkinterDnD

class FolderCompareApp(TkinterDnD.Tk):
    def __init__(self):
        super().__init__()
        self.title("Folder Comparator")
        self.geometry("750x600")
        self.configure(bg="#f4f5f7")
        
        self.ref_folder = None
        self.prod_folder = None

        self.setup_styles()
        self.setup_ui()

    def setup_styles(self):
        style = ttk.Style(self)
        if 'clam' in style.theme_names():
            style.theme_use('clam')
            
        style.configure("TButton",
                        font=("Helvetica", 11, "bold"),
                        padding=10,
                        background="#4a90e2",
                        foreground="white")
        style.map("TButton",
                  background=[("active", "#357abd")])
                  
        style.configure("Secondary.TButton",
                        font=("Helvetica", 11, "bold"),
                        padding=10,
                        background="#6c757d",
                        foreground="white")
        style.map("Secondary.TButton",
                  background=[("active", "#5a6268")])
                  
        style.configure("Header.TLabel",
                        font=("Helvetica", 18, "bold"),
                        background="#f4f5f7",
                        foreground="#333333")

    def setup_ui(self):
        main_frame = tk.Frame(self, bg="#f4f5f7", padx=25, pady=25)
        main_frame.pack(fill=tk.BOTH, expand=True)

        header = ttk.Label(main_frame, text="Folder Comparison Tool", style="Header.TLabel", anchor="center")
        header.pack(fill=tk.X, pady=(0, 20))

        zones_frame = tk.Frame(main_frame, bg="#f4f5f7")
        zones_frame.pack(fill=tk.X, pady=(0, 20))
        zones_frame.columnconfigure(0, weight=1)
        zones_frame.columnconfigure(1, weight=1)

        self.ref_label = self.create_drop_zone(zones_frame, "Reference Folder", 0, self.on_drop_ref)
        self.prod_label = self.create_drop_zone(zones_frame, "Production Folder", 1, self.on_drop_prod)

        # Buttons Frame
        btn_frame = tk.Frame(main_frame, bg="#f4f5f7")
        btn_frame.pack(fill=tk.X, pady=(0, 20))
        
        compare_btn = ttk.Button(btn_frame, text="Compare Folders", command=self.compare_folders)
        compare_btn.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        
        export_btn = ttk.Button(btn_frame, text="Export to TXT", style="Secondary.TButton", command=self.export_to_txt)
        export_btn.pack(side=tk.RIGHT, fill=tk.X, expand=True, padx=(10, 0))

        results_lbl = tk.Label(main_frame, text="Comparison Results:", bg="#f4f5f7", 
                               font=("Helvetica", 11, "bold"), anchor="w")
        results_lbl.pack(fill=tk.X, pady=(0, 5))

        list_frame = tk.Frame(main_frame)
        list_frame.pack(fill=tk.BOTH, expand=True)
        
        scrollbar = ttk.Scrollbar(list_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.results_list = tk.Listbox(list_frame, yscrollcommand=scrollbar.set, 
                                       font=("Helvetica", 10), bd=1, relief="solid", 
                                       selectbackground="#e6f0fa", selectforeground="black")
        self.results_list.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.results_list.yview)

    def create_drop_zone(self, parent, title, col, drop_callback):
        zone = tk.Frame(parent, bg="#ffffff", bd=1, relief="solid", padx=10, pady=40)
        zone.grid(row=0, column=col, padx=10, sticky="nsew")
        
        lbl = tk.Label(zone, text=f"Drag & Drop\n{title}\nHere", 
                       bg="#ffffff", fg="#555555", font=("Helvetica", 11))
        lbl.pack(expand=True)
        
        zone.drop_target_register(DND_FILES)
        zone.dnd_bind('<<Drop>>', drop_callback)
        lbl.drop_target_register(DND_FILES)
        lbl.dnd_bind('<<Drop>>', drop_callback)
        
        return lbl

    def clean_path(self, path_string):
        return path_string.strip('{}')

    def on_drop_ref(self, event):
        path = self.clean_path(event.data)
        if os.path.isdir(path):
            self.ref_folder = path
            self.ref_label.config(text=f"Selected:\n{os.path.basename(path)}", fg="#4a90e2", font=("Helvetica", 11, "bold"))
        else:
            self.ref_label.config(text="Invalid folder!\nPlease drop a folder.", fg="red")

    def on_drop_prod(self, event):
        path = self.clean_path(event.data)
        if os.path.isdir(path):
            self.prod_folder = path
            self.prod_label.config(text=f"Selected:\n{os.path.basename(path)}", fg="#4a90e2", font=("Helvetica", 11, "bold"))
        else:
            self.prod_label.config(text="Invalid folder!\nPlease drop a folder.", fg="red")

    def get_relative_files(self, folder):
        files_set = set()
        base_path = Path(folder)
        for path in base_path.rglob('*'):
            if path.is_file():
                files_set.add(str(path.relative_to(base_path)))
        return files_set

    def compare_folders(self):
        if not self.ref_folder or not self.prod_folder:
            messagebox.showwarning("Missing Folders", "Please drag and drop both folders before comparing.")
            return
            
        self.results_list.delete(0, tk.END)
        
        ref_files = self.get_relative_files(self.ref_folder)
        prod_files = self.get_relative_files(self.prod_folder)
        
        missing_files = sorted(list(ref_files - prod_files))
        
        if not missing_files:
            self.results_list.insert(tk.END, "✅ Match perfect: All reference files exist in production.")
            self.results_list.itemconfig(tk.END, {'fg': 'green'})
        else:
            self.results_list.insert(tk.END, f"Found {len(missing_files)} missing files in production:")
            self.results_list.itemconfig(tk.END, {'fg': '#333333'})
            self.results_list.insert(tk.END, "")
            for f in missing_files:
                self.results_list.insert(tk.END, f"❌ {f}")
                self.results_list.itemconfig(tk.END, {'fg': 'red'})

    def export_to_txt(self):
        if self.results_list.size() == 0:
            messagebox.showinfo("Nothing to export", "Please run a comparison first before exporting.")
            return
            
        filepath = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text Files", "*.txt"), ("All Files", "*.*")],
            title="Save Results As"
        )
        
        if not filepath:
            return 
            
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write("Folder Comparison Results\n")
                f.write("=========================\n")
                f.write(f"Reference Folder:  {self.ref_folder}\n")
                f.write(f"Production Folder: {self.prod_folder}\n")
                f.write("-------------------------\n\n")
                
                for i in range(self.results_list.size()):
                    f.write(self.results_list.get(i) + "\n")
                    
            messagebox.showinfo("Export Successful", f"Results successfully exported to:\n{filepath}")
        except Exception as e:
            messagebox.showerror("Export Error", f"Failed to save the file:\n{str(e)}")

if __name__ == '__main__':
    app = FolderCompareApp()
    app.mainloop()