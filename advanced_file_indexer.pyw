"""
Project File Indexer - Fast Re-Index Edition
Includes: Automatic & Manual JSON Caching, Multi-Filter (Text + Extension), 
Persistent Sorting, Folder Tree Browser, Empty Folder Tracking, Context Menus, and Data Export.
"""

import sys
import subprocess
import importlib
import os
import shutil
import platform
import json
import subprocess as sp
from pathlib import Path
from datetime import datetime
import ctypes
import string

def install_package(package_name):
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", package_name, "--quiet"])
        return True
    except:
        return False

def check_import(import_name):
    try:
        importlib.import_module(import_name)
        return True
    except ImportError:
        return False

# Ensure dependencies are present
REQUIRED_DEPENDENCIES = {'tkinter': None, 'tkinterdnd2': 'tkinterdnd2'}
for imp, pkg in REQUIRED_DEPENDENCIES.items():
    if not check_import(imp) and pkg:
        install_package(pkg)

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from tkinterdnd2 import DND_FILES, TkinterDnD

def unc_to_drive_letter(path):
    """Normalizes slashes and converts a Windows UNC path to its mapped drive letter."""
    norm_path = os.path.normpath(path)
    
    if platform.system() != 'Windows' or not norm_path.startswith('\\\\'):
        return norm_path

    mpr = ctypes.windll.mpr
    norm_lower = norm_path.lower()

    for letter in string.ascii_uppercase:
        drive = f"{letter}:"
        buf_len = ctypes.c_ulong(1024)
        buf = ctypes.create_unicode_buffer(buf_len.value)
        
        # Returns 0 (NO_ERROR) if the drive letter is a mapped network drive
        if mpr.WNetGetConnectionW(drive, buf, ctypes.byref(buf_len)) == 0:
            remote_path = os.path.normpath(buf.value).lower()
            if norm_lower == remote_path or norm_lower.startswith(remote_path + '\\'):
                return drive + norm_path[len(remote_path):]

    return norm_path

class ProjectIndexer:
    def __init__(self, root):
        self.root = root
        self.root.title("Project File Indexer")
        self.root.geometry("1400x800")

        self.project_folder = None
        self.data = {"folders": [], "files": [], "empty_folders": []}
        self.available_extensions = ["All Extensions"]
        
        # Sorting/State
        self.file_sort_column = "path"
        self.file_sort_reverse = False
        self.last_repo_folder = None
        self.last_indexed_date = "Never"

        self.setup_ui()

    def setup_ui(self):
        # Header
        header_frame = ttk.Frame(self.root, padding="10")
        header_frame.pack(fill=tk.X)

        self.drop_label = tk.Label(
            header_frame, text="Drag & Drop Project Folder Here\nDate of last index: N/A",
            bg="#e3f2fd", fg="#1976d2", font=("Arial", 12, "bold"),
            relief=tk.RIDGE, height=3
        )
        self.drop_label.pack(fill=tk.X, pady=(0, 5))
        self.drop_label.drop_target_register(DND_FILES)
        self.drop_label.dnd_bind('<<Drop>>', self.on_drop)

        # Control Bar for Cache & Status
        ctrl_frame = ttk.Frame(header_frame)
        ctrl_frame.pack(fill=tk.X, pady=(2, 0))

        self.status_label = ttk.Label(ctrl_frame, text="Ready", foreground="green")
        self.status_label.pack(side=tk.LEFT)

        self.btn_reindex = ttk.Button(ctrl_frame, text="売 Force Full Re-Index", command=self.force_reindex, state="disabled")
        self.btn_reindex.pack(side=tk.RIGHT, padx=2)

        self.btn_save_cache = ttk.Button(ctrl_frame, text="沈 Save Cache Now", command=self.save_index_cache, state="disabled")
        self.btn_save_cache.pack(side=tk.RIGHT, padx=2)

        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        self.setup_folders_tab()
        self.setup_files_tab()
        self.setup_empty_folders_tab()

    # --- TAB SETUP ---

    def setup_folders_tab(self):
        folders_frame = ttk.Frame(self.notebook)
        self.notebook.add(folders_frame, text="Folders")

        toolbar = ttk.Frame(folders_frame, padding="5")
        toolbar.pack(fill=tk.X)
        ttk.Button(toolbar, text="Export Folders to TXT", command=self.export_folders_to_txt).pack(side=tk.LEFT)

        paned = ttk.PanedWindow(folders_frame, orient=tk.HORIZONTAL)
        paned.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Left: List
        self.folders_tree = ttk.Treeview(paned, columns=("path",), show="headings")
        self.folders_tree.heading("path", text="Folder Path")
        paned.add(self.folders_tree, weight=1)
        self.folders_tree.bind('<Button-3>', self.show_folder_context_menu)

        # Right: Tree browser
        self.browse_tree = ttk.Treeview(paned, columns=("type", "modified"), show="tree headings")
        self.browse_tree.heading("#0", text="Name")
        self.browse_tree.heading("type", text="Type")
        paned.add(self.browse_tree, weight=1)
        
        self.folders_tree.bind('<Double-1>', self.open_folder_in_tree)
        self.browse_tree.bind('<<TreeviewOpen>>', self.on_browse_tree_open)

    def setup_files_tab(self):
        files_frame = ttk.Frame(self.notebook)
        self.notebook.add(files_frame, text="Files")

        toolbar = ttk.Frame(files_frame, padding="5")
        toolbar.pack(fill=tk.X)

        ttk.Label(toolbar, text="Search:").pack(side=tk.LEFT)
        self.search_entry = ttk.Entry(toolbar, width=20)
        self.search_entry.pack(side=tk.LEFT, padx=5)
        self.search_entry.bind('<KeyRelease>', lambda e: self.refresh_file_view())

        ttk.Label(toolbar, text="Ext:").pack(side=tk.LEFT)
        self.ext_filter_var = tk.StringVar(value="All Extensions")
        self.ext_filter_combo = ttk.Combobox(toolbar, textvariable=self.ext_filter_var, width=12, state="readonly")
        self.ext_filter_combo.pack(side=tk.LEFT, padx=5)
        self.ext_filter_combo.bind("<<ComboboxSelected>>", lambda e: self.refresh_file_view())

        ttk.Button(toolbar, text="Reset", command=self.reset_filters).pack(side=tk.LEFT)
        ttk.Button(toolbar, text="搭 Copy Selected", command=self.copy_selected_to_repo).pack(side=tk.LEFT, padx=10)
        ttk.Button(toolbar, text="Export Files to TXT", command=self.export_files_to_txt).pack(side=tk.LEFT)
        ttk.Button(toolbar, text="Delete Selected", command=self.delete_selected_files).pack(side=tk.RIGHT)

        container = ttk.Frame(files_frame)
        container.pack(fill=tk.BOTH, expand=True)

        self.files_tree = ttk.Treeview(
            container, columns=("path", "type", "size", "modified"),
            show="headings", selectmode="extended"
        )
        
        self.files_tree.heading("path", text="File Path", command=lambda: self.set_sort("path"))
        self.files_tree.heading("type", text="Type", command=lambda: self.set_sort("type"))
        self.files_tree.heading("size", text="Size", command=lambda: self.set_sort("raw_size"))
        self.files_tree.heading("modified", text="Date Modified", command=lambda: self.set_sort("modified"))

        for col, w in zip(("path", "type", "size", "modified"), (600, 80, 100, 150)):
            self.files_tree.column(col, width=w)

        vsb = ttk.Scrollbar(container, orient="vertical", command=self.files_tree.yview)
        self.files_tree.configure(yscrollcommand=vsb.set)
        
        self.files_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.files_tree.bind('<Button-3>', self.show_file_context_menu)

    def setup_empty_folders_tab(self):
        empty_frame = ttk.Frame(self.notebook)
        self.notebook.add(empty_frame, text="Empty Folders")

        toolbar = ttk.Frame(empty_frame, padding="5")
        toolbar.pack(fill=tk.X)
        ttk.Button(toolbar, text="Export Empty Folders to TXT", command=self.export_empty_folders_to_txt).pack(side=tk.LEFT)
        
        self.empty_tree = ttk.Treeview(empty_frame, columns=("path",), show="headings")
        self.empty_tree.heading("path", text="Empty Folder Path")
        self.empty_tree.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        self.empty_tree.bind('<Button-3>', self.show_empty_folder_context_menu)

    # --- CORE & CACHING LOGIC ---

    def format_size(self, num):
        for unit in ['B', 'KB', 'MB', 'GB']:
            if abs(num) < 1024.0: return f"{num:3.1f} {unit}"
            num /= 1024.0
        return f"{num:.1f} TB"

    def get_cache_file_path(self):
        if not self.project_folder: return None
        return os.path.join(self.project_folder, ".indexer_cache.json")

    def on_drop(self, event):
        path = unc_to_drive_letter(event.data.strip('{}'))
        if os.path.isdir(path):
            self.project_folder = path
            self.btn_reindex.config(state="normal")
            self.btn_save_cache.config(state="normal")
            self.load_project()

    def update_header_ui(self):
        self.drop_label.config(text=f"Project Folder: {self.project_folder}\nDate of last index: {self.last_indexed_date}")

    def load_project(self):
        self.status_label.config(text="Checking for cached index...", foreground="orange")
        self.root.update()

        if self.load_index_cache():
            return

        self.full_scan_project()

    def load_index_cache(self):
        cache_file = self.get_cache_file_path()
        if cache_file and os.path.exists(cache_file):
            try:
                with open(cache_file, "r", encoding="utf-8") as f:
                    cache_payload = json.load(f)
                    self.data = cache_payload.get("data", {"folders": [], "files": [], "empty_folders": []})

                exts = {f["type"] for f in self.data["files"]}
                self.available_extensions = ["All Extensions"] + sorted(list(exts))
                self.ext_filter_combo['values'] = self.available_extensions

                self.update_ui_views()
                self.last_indexed_date = cache_payload.get("last_indexed", "Unknown")
                self.update_header_ui()

                self.status_label.config(
                    text=f"Loaded from cache ({self.last_indexed_date}): {os.path.basename(self.project_folder)}", 
                    foreground="#0066cc"
                )
                return True
            except Exception as e:
                print(f"Cache load failed: {e}")
        return False

    def save_index_cache(self):
        cache_file = self.get_cache_file_path()
        if not cache_file:
            return

        try:
            self.last_indexed_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            cache_payload = {
                "project_folder": self.project_folder,
                "last_indexed": self.last_indexed_date,
                "data": self.data
            }
            with open(cache_file, "w", encoding="utf-8") as f:
                json.dump(cache_payload, f, indent=2)
            
            self.update_header_ui()
            self.status_label.config(text=f"Cache saved successfully: {os.path.basename(self.project_folder)}", foreground="green")
        except Exception as e:
            messagebox.showerror("Cache Error", f"Failed to save index cache:\n{str(e)}")

    def force_reindex(self):
        if self.project_folder:
            self.full_scan_project()

    def full_scan_project(self):
        self.status_label.config(text="Indexing file system...", foreground="orange")
        self.root.update()

        self.data = {"folders": [], "files": [], "empty_folders": []}
        exts = set()

        for root, dirs, files in os.walk(self.project_folder):
            # Removed hidden folder/file exclusions to index absolutely everything
            self.data["folders"].append({"path": root})
            
            if not files and not dirs and root != self.project_folder:
                self.data["empty_folders"].append({"path": root})

            for f in files:
                f_path = os.path.join(root, f)
                suffix = Path(f_path).suffix.lower() or "no ext"
                exts.add(suffix)
                
                try:
                    s = os.stat(f_path)
                    self.data["files"].append({
                        "path": f_path, "type": suffix, "raw_size": s.st_size,
                        "size_str": self.format_size(s.st_size),
                        "modified": datetime.fromtimestamp(s.st_mtime).strftime("%Y-%m-%d %H:%M:%S")
                    })
                except: continue

        self.available_extensions = ["All Extensions"] + sorted(list(exts))
        self.ext_filter_combo['values'] = self.available_extensions

        self.update_ui_views()
        self.save_index_cache()
        self.status_label.config(text=f"Indexed & Cached: {os.path.basename(self.project_folder)}", foreground="green")

    def update_ui_views(self):
        self.folders_tree.delete(*self.folders_tree.get_children())
        for d in self.data["folders"]: 
            self.folders_tree.insert("", "end", values=(d["path"],))
        
        self.empty_tree.delete(*self.empty_tree.get_children())
        for d in self.data["empty_folders"]: 
            self.empty_tree.insert("", "end", values=(d["path"],))

        self.refresh_file_view()

    def set_sort(self, col):
        if self.file_sort_column == col: 
            self.file_sort_reverse = not self.file_sort_reverse
        else:
            self.file_sort_column = col
            self.file_sort_reverse = False
        self.refresh_file_view()

    def refresh_file_view(self):
        query = self.search_entry.get().lower()
        ext_sel = self.ext_filter_var.get().lower()

        filtered = [
            f for f in self.data["files"] 
            if (query in f["path"].lower()) and 
               (ext_sel == "all extensions" or f["type"] == ext_sel)
        ]

        filtered.sort(key=lambda x: x.get(self.file_sort_column, ""), reverse=self.file_sort_reverse)

        self.files_tree.delete(*self.files_tree.get_children())
        for f in filtered:
            self.files_tree.insert("", "end", values=(f["path"], f["type"], f["size_str"], f["modified"]))

    def reset_filters(self):
        self.search_entry.delete(0, "end")
        self.ext_filter_var.set("All Extensions")
        self.refresh_file_view()

    # --- EXPORT METHODS ---

    def export_folders_to_txt(self):
        if not self.project_folder:
            messagebox.showwarning("No Data", "Please load a project folder first.")
            return

        file_path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text Files", "*.txt"), ("All Files", "*.*")],
            title="Export Folders Data",
            initialfile="folders_export.txt"
        )
        if not file_path: return

        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(f"=== Project File Indexer - Folders Export ===\n")
                f.write(f"Project Folder: {self.project_folder}\n")
                f.write(f"Date of last index: {self.last_indexed_date}\n")
                f.write(f"Export Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
                f.write("--- FOLDERS ---\n")
                for folder in self.data["folders"]:
                    f.write(f"{folder['path']}\n")

            messagebox.showinfo("Export Successful", f"Folders data exported to:\n{file_path}")
        except Exception as e:
            messagebox.showerror("Export Error", f"An error occurred while exporting:\n{str(e)}")

    def export_files_to_txt(self):
        if not self.project_folder:
            messagebox.showwarning("No Data", "Please load a project folder first.")
            return

        file_path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text Files", "*.txt"), ("All Files", "*.*")],
            title="Export Files Data",
            initialfile="files_export.txt"
        )
        if not file_path: return

        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(f"=== Project File Indexer - Files Export ===\n")
                f.write(f"Project Folder: {self.project_folder}\n")
                f.write(f"Date of last index: {self.last_indexed_date}\n")
                f.write(f"Export Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
                f.write("--- FILES ---\n")
                
                for item in self.files_tree.get_children():
                    vals = self.files_tree.item(item, 'values')
                    f.write(f"{vals[0]} | Type: {vals[1]} | Size: {vals[2]} | Modified: {vals[3]}\n")

            messagebox.showinfo("Export Successful", f"Files data exported to:\n{file_path}")
        except Exception as e:
            messagebox.showerror("Export Error", f"An error occurred while exporting:\n{str(e)}")

    def export_empty_folders_to_txt(self):
        if not self.project_folder:
            messagebox.showwarning("No Data", "Please load a project folder first.")
            return

        file_path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text Files", "*.txt"), ("All Files", "*.*")],
            title="Export Empty Folders Data",
            initialfile="empty_folders_export.txt"
        )
        if not file_path: return

        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(f"=== Project File Indexer - Empty Folders Export ===\n")
                f.write(f"Project Folder: {self.project_folder}\n")
                f.write(f"Date of last index: {self.last_indexed_date}\n")
                f.write(f"Export Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
                f.write("--- EMPTY FOLDERS ---\n")
                if not self.data["empty_folders"]:
                    f.write("(None)\n")
                else:
                    for empty in self.data["empty_folders"]:
                        f.write(f"{empty['path']}\n")

            messagebox.showinfo("Export Successful", f"Empty folders data exported to:\n{file_path}")
        except Exception as e:
            messagebox.showerror("Export Error", f"An error occurred while exporting:\n{str(e)}")

    # --- ACTIONS & CONTEXT MENUS ---

    def open_path(self, path):
        try:
            path = os.path.normpath(path)
            if platform.system() == 'Windows': os.startfile(path)
            elif platform.system() == 'Darwin': sp.Popen(['open', path])
            else: sp.Popen(['xdg-open', path])
        except Exception as e: messagebox.showerror("Error", str(e))
        

    def show_file_context_menu(self, event):
        item = self.files_tree.identify_row(event.y)
        if not item: return

        if item not in self.files_tree.selection():
            self.files_tree.selection_set(item)

        selected_items = self.files_tree.selection()
        sel_count = len(selected_items)
        path = self.files_tree.item(item, 'values')[0]

        menu = tk.Menu(self.root, tearoff=0)
        if sel_count == 1:
            menu.add_command(label="Open File", command=lambda: self.open_path(path))
            menu.add_command(label="Open Containing Folder", command=lambda: self.open_path(os.path.dirname(path)))
            menu.add_separator()

        menu.add_command(
            label=f"Copy {sel_count} File(s) to Repository...", 
            command=self.copy_selected_to_repo
        )
        menu.post(event.x_root, event.y_root)

    def show_folder_context_menu(self, event):
        item = self.folders_tree.identify_row(event.y)
        if not item: return
        path = self.folders_tree.item(item, 'values')[0]
        menu = tk.Menu(self.root, tearoff=0)
        menu.add_command(label="Open Folder", command=lambda: self.open_path(path))
        menu.post(event.x_root, event.y_root)

    def show_empty_folder_context_menu(self, event):
        item = self.empty_tree.identify_row(event.y)
        if not item: return
        path = self.empty_tree.item(item, 'values')[0]
        menu = tk.Menu(self.root, tearoff=0)
        menu.add_command(label="Open Folder", command=lambda: self.open_path(path))
        menu.add_command(label="Delete Folder", command=self.delete_empty_folders)
        menu.post(event.x_root, event.y_root)

    def open_folder_in_tree(self, event):
        sel = self.folders_tree.selection()
        if not sel: return
        path = self.folders_tree.item(sel[0], 'values')[0]
        self.browse_tree.delete(*self.browse_tree.get_children())
        
        root_node = self.browse_tree.insert("", "end", text=os.path.basename(path), open=True)
        self._populate_browse(root_node, path)

    def _populate_browse(self, parent, path):
        try:
            for entry in os.scandir(path):
                # Removed hidden entry exclusions to show all items in the tree browser
                node = self.browse_tree.insert(parent, "end", text=entry.name, values=("Folder" if entry.is_dir() else "File",))
                if entry.is_dir(): self.browse_tree.insert(node, "end", text="dummy")
        except: pass

    def on_browse_tree_open(self, event):
        pass

    def copy_selected_to_repo(self):
        selected_items = self.files_tree.selection()
        if not selected_items:
            messagebox.showwarning("No Selection", "Please select at least one file to copy.")
            return

        target_dir = filedialog.askdirectory(
            title="Select Repository Folder",
            initialdir=self.last_repo_folder or self.project_folder
        )
        
        if not target_dir: return

        self.last_repo_folder = target_dir
        copied_count = 0

        for item in selected_items:
            src_path = self.files_tree.item(item, 'values')[0]
            if os.path.isfile(src_path):
                try:
                    shutil.copy2(src_path, target_dir)
                    copied_count += 1
                except Exception as e:
                    messagebox.showerror("Error", f"Failed to copy {src_path}:\n{e}")

        messagebox.showinfo("Success", f"Successfully copied {copied_count} file(s) to:\n{target_dir}")

    def delete_selected_files(self):
        pass

    def delete_empty_folders(self):
        pass

if __name__ == "__main__":
    root = TkinterDnD.Tk()
    app = ProjectIndexer(root)
    root.mainloop()