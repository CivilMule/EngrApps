"""
Project File Indexer - Updated with Automatic Dependency Installation
"""

# ============================================================================
# DEPENDENCY MANAGEMENT
# ============================================================================

import sys
import subprocess
import importlib


def install_package(package_name):
    """Install a package using pip"""
    print(f"Installing {package_name}...")
    try:
        subprocess.check_call([
            sys.executable,
            "-m",
            "pip",
            "install",
            package_name,
            "--quiet"
        ])
        print(f"Successfully installed {package_name}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"Failed to install {package_name}: {str(e)}")
        return False


def check_import(import_name):
    """Check if a module can be imported"""
    try:
        importlib.import_module(import_name)
        return True
    except ImportError:
        return False


def ensure_dependencies(dependencies):
    """Ensure all required dependencies are installed"""
    missing = []
    failed = []

    print("Checking dependencies...")

    for import_name, package_name in dependencies.items():
        if check_import(import_name):
            print(f"OK {import_name} is available")
        else:
            if package_name is None:
                print(f"MISSING {import_name} is not available (built-in module missing)")
                missing.append(import_name)
            else:
                print(f"NOT INSTALLED {import_name} is not installed")
                missing.append(package_name)

    if missing:
        print(f"\nInstalling {len(missing)} missing package(s)...")

        for package in missing:
            if package in [k for k, v in dependencies.items() if v is None]:
                print(f"Cannot install {package} (should be built-in)")
                failed.append(package)
                continue

            if not install_package(package):
                failed.append(package)

        if failed:
            print("\n" + "=" * 60)
            print("ERROR: Failed to install some dependencies:")
            for pkg in failed:
                print(f"  - {pkg}")
            print("\nPlease install them manually using:")
            print(f"  pip install {' '.join(failed)}")
            print("=" * 60)
            return False
        else:
            print("\nAll dependencies installed successfully!\n")
    else:
        print("All dependencies are already installed\n")

    return True


# ============================================================================
# DEFINE AND INSTALL DEPENDENCIES
# ============================================================================

REQUIRED_DEPENDENCIES = {
    'tkinter': None,               # Built-in (usually), no pip install
    'tkinterdnd2': 'tkinterdnd2',  # Drag and drop support
}

if not ensure_dependencies(REQUIRED_DEPENDENCIES):
    print("\nExiting due to missing dependencies.")
    sys.exit(1)


# ============================================================================
# MAIN APPLICATION CODE
# ============================================================================

import tkinter as tk
from tkinter import ttk, messagebox
from tkinterdnd2 import DND_FILES, TkinterDnD
import json
import os
import shutil
import platform
from pathlib import Path
from datetime import datetime
import webbrowser


class ProjectIndexer:
    def __init__(self, root):
        self.root = root
        self.root.title("Project File Indexer")
        self.root.geometry("700x800")

        self.project_folder = None
        self.resources_folder = None
        self.json_path = None
        self.data = {
            "metadata": {},
            "folders": [],
            "files": [],
            "empty_folders": []
        }

        self.file_sort_column = None
        self.file_sort_reverse = False

        # Default fields that cannot be deleted or renamed
        self.default_metadata_tags = [
            "Project Name",
            "Project Number",
            "Client",
            "Project Lead",
            "Deputy Project Lead",
            "Project Description",
            "Department 52 Bridge Folder",
            "Inspection Photos",
            "Latest Inspection Report",
            "Immediate Past Inspection Report",
            "Latitude, Longitude"
        ]

        self.setup_ui()

    def setup_ui(self):
        header_frame = ttk.Frame(self.root, padding="10")
        header_frame.pack(fill=tk.X)

        self.drop_label = tk.Label(
            header_frame,
            text="Drag & Drop Project Folder Here",
            bg="#e3f2fd",
            fg="#1976d2",
            font=("Arial", 14, "bold"),
            relief=tk.RIDGE,
            height=3
        )
        self.drop_label.pack(fill=tk.X, pady=(0, 10))
        self.drop_label.drop_target_register(DND_FILES)
        self.drop_label.dnd_bind('<<Drop>>', self.on_drop)

        self.status_label = ttk.Label(header_frame, text="Ready", foreground="green", font=("Arial", 10))
        self.status_label.pack()

        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        self.setup_data_tab()
        self.setup_folders_tab()
        self.setup_files_tab()
        self.setup_empty_folders_tab()

    def setup_data_tab(self):
        data_frame = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(data_frame, text="Data")

        # Toolbar
        toolbar = ttk.Frame(data_frame)
        toolbar.pack(fill=tk.X, pady=(0, 10))

        ttk.Button(toolbar, text="➕ Add Row", command=self.add_metadata_row).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="❌ Delete Selected", command=self.delete_metadata_row).pack(side=tk.LEFT, padx=2)
        ttk.Label(toolbar, text=" | ").pack(side=tk.LEFT)
        ttk.Button(toolbar, text="▶ Open Path (If Valid)", command=self.open_selected_path).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="🗺 Open in Google Maps", command=self.open_google_maps).pack(side=tk.LEFT, padx=2)

        ttk.Button(toolbar, text="💾 Save Metadata", command=self.save_all_metadata).pack(side=tk.RIGHT, padx=2)

        # Table Container
        tree_container = ttk.Frame(data_frame)
        tree_container.pack(fill=tk.BOTH, expand=True)

        vsb = ttk.Scrollbar(tree_container, orient="vertical")
        hsb = ttk.Scrollbar(tree_container, orient="horizontal")

        self.metadata_tree = ttk.Treeview(
            tree_container,
            columns=("tag", "value"),
            show="headings",
            yscrollcommand=vsb.set,
            xscrollcommand=hsb.set
        )

        # Configure style for locked default fields (graying them out)
        self.metadata_tree.tag_configure('locked', foreground='#777777')

        vsb.config(command=self.metadata_tree.yview)
        hsb.config(command=self.metadata_tree.xview)

        self.metadata_tree.heading("tag", text="Tag / Field Name")
        self.metadata_tree.heading("value", text="Value (Double-click to edit)")

        self.metadata_tree.column("tag", width=250, anchor=tk.W)
        self.metadata_tree.column("value", width=400, anchor=tk.W)

        self.metadata_tree.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        vsb.grid(row=0, column=1, sticky=(tk.N, tk.S))
        hsb.grid(row=1, column=0, sticky=(tk.W, tk.E))

        tree_container.grid_rowconfigure(0, weight=1)
        tree_container.grid_columnconfigure(0, weight=1)

        self.metadata_tree.bind('<Double-1>', self.edit_metadata_cell)

    def add_metadata_row(self):
        """Add a new empty row to the metadata table"""
        self.metadata_tree.insert("", tk.END, values=("New Tag", ""))
        self.save_all_metadata()

    def delete_metadata_row(self):
        """Delete selected rows from the metadata table"""
        selection = self.metadata_tree.selection()
        if not selection:
            return
        
        items_to_delete = []
        locked_selected = False

        for item in selection:
            tag = self.metadata_tree.item(item, 'values')[0]
            if tag in self.default_metadata_tags:
                locked_selected = True
            else:
                items_to_delete.append(item)

        if locked_selected:
            messagebox.showwarning(
                "Warning", 
                "Default fields are grayed out and cannot be deleted.\nOnly custom fields will be removed."
            )

        if not items_to_delete:
            return

        if messagebox.askyesno("Confirm Delete", f"Remove {len(items_to_delete)} custom metadata tag(s)?"):
            for item in items_to_delete:
                self.metadata_tree.delete(item)
            self.save_all_metadata()

    def edit_metadata_cell(self, event):
        """Double click to edit metadata tags or values"""
        selection = self.metadata_tree.selection()
        if not selection:
            return

        item = selection[0]
        column = self.metadata_tree.identify_column(event.x)
        col_index = int(column.replace('#', '')) - 1

        if col_index not in [0, 1]:
            return

        values = list(self.metadata_tree.item(item, 'values'))
        tag_name = values[0]
        old_value = values[col_index]

        # Prevent editing the field NAME for default tags
        if col_index == 0 and tag_name in self.default_metadata_tags:
            messagebox.showinfo(
                "Locked Field", 
                "Default field names cannot be modified. You may only edit their values."
            )
            return

        edit_win = tk.Toplevel(self.root)
        edit_win.title("Edit Metadata")
        edit_win.geometry("600x250")
        edit_win.transient(self.root)
        edit_win.grab_set()

        label_text = "Tag / Field Name:" if col_index == 0 else "Value:"
        ttk.Label(edit_win, text=label_text).pack(pady=10, padx=10, anchor=tk.W)
        
        # Use a Text widget for values so multi-line descriptions are supported easily
        text_widget = tk.Text(edit_win, width=70, height=8, font=("Arial", 10))
        text_widget.pack(pady=5, padx=10, fill=tk.BOTH, expand=True)
        text_widget.insert('1.0', old_value)
        text_widget.focus()

        def save_edit():
            new_value = text_widget.get('1.0', 'end-1c').strip()
            values[col_index] = new_value
            self.metadata_tree.item(item, values=tuple(values))
            
            # If they rename a custom tag to a default tag, we should re-apply formatting 
            # by saving and reloading the UI (or just letting the save loop handle it).
            self.save_all_metadata()
            self.populate_ui() 
            edit_win.destroy()

        btn_frame = ttk.Frame(edit_win)
        btn_frame.pack(pady=10)
        ttk.Button(btn_frame, text="Save", command=save_edit).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Cancel", command=edit_win.destroy).pack(side=tk.LEFT, padx=5)

    def open_selected_path(self):
        """Open the path stored in the selected metadata value."""
        selection = self.metadata_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Select a row containing a valid path first.")
            return

        item = selection[0]
        tag, path = self.metadata_tree.item(item, 'values')
        path = str(path).strip()

        if not path:
            messagebox.showwarning("Warning", f'No path entered for "{tag}".')
            return
        if not os.path.exists(path):
            messagebox.showerror("Error", f'Path not found or invalid:\n{path}')
            return
        
        self.open_file_or_folder(path)

    def open_google_maps(self):
        """Open Google Maps for the Latitude, Longitude tag"""
        latlong_value = None
        
        # Check selected row first
        selection = self.metadata_tree.selection()
        if selection:
            item = selection[0]
            tag, val = self.metadata_tree.item(item, 'values')
            if tag == "Latitude, Longitude":
                latlong_value = str(val).strip()
        
        # If not selected, search the dictionary
        if not latlong_value:
            latlong_value = self.data["metadata"].get("Latitude, Longitude", "").strip()

        if not latlong_value:
            messagebox.showwarning("Warning", "Please enter a value for the 'Latitude, Longitude' tag.")
            return

        try:
            parts = latlong_value.split(",")
            if len(parts) != 2:
                raise ValueError("Must have exactly two values separated by a comma")

            lat = float(parts[0].strip())
            lon = float(parts[1].strip())

            if not (-90 <= lat <= 90):
                raise ValueError("Latitude must be between -90 and 90")
            if not (-180 <= lon <= 180):
                raise ValueError("Longitude must be between -180 and 180")

            maps_url = f"https://www.google.com/maps?q={lat},{lon}"
            webbrowser.open(maps_url)

        except ValueError as e:
            messagebox.showerror(
                "Error",
                f"Invalid coordinates: {e}\n\nPlease enter in decimal format, e.g.:\n  35.6762, 139.6503"
            )

    def save_all_metadata(self):
        if not self.project_folder:
            return

        new_metadata = {}
        for item in self.metadata_tree.get_children():
            tag, val = self.metadata_tree.item(item, 'values')
            if tag:
                new_metadata[str(tag)] = str(val)

        self.data["metadata"] = new_metadata
        self.save_json()

    def setup_folders_tab(self):
        folders_frame = ttk.Frame(self.notebook)
        self.notebook.add(folders_frame, text="Folders")

        toolbar = ttk.Frame(folders_frame, padding="5")
        toolbar.pack(fill=tk.X)
        ttk.Label(toolbar, text="All project folders (double-click to rename, right-click to open)").pack(side=tk.LEFT)

        tree_container = ttk.Frame(folders_frame)
        tree_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        vsb = ttk.Scrollbar(tree_container, orient="vertical")
        hsb = ttk.Scrollbar(tree_container, orient="horizontal")

        self.folders_tree = ttk.Treeview(
            tree_container,
            columns=("path",),
            show="headings",
            yscrollcommand=vsb.set,
            xscrollcommand=hsb.set
        )

        vsb.config(command=self.folders_tree.yview)
        hsb.config(command=self.folders_tree.xview)

        self.folders_tree.heading("path", text="Folder Path")
        self.folders_tree.column("path", width=600)

        self.folders_tree.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        vsb.grid(row=0, column=1, sticky=(tk.N, tk.S))
        hsb.grid(row=1, column=0, sticky=(tk.W, tk.E))

        tree_container.grid_rowconfigure(0, weight=1)
        tree_container.grid_columnconfigure(0, weight=1)

        self.folders_tree.bind('<Double-1>', self.edit_folder_path)
        self.folders_tree.bind('<Button-3>', self.show_folder_context_menu)

    def setup_files_tab(self):
        files_frame = ttk.Frame(self.notebook)
        self.notebook.add(files_frame, text="Files")

        toolbar = ttk.Frame(files_frame, padding="5")
        toolbar.pack(fill=tk.X)

        ttk.Label(toolbar, text="Search:").pack(side=tk.LEFT, padx=5)
        self.search_entry = ttk.Entry(toolbar, width=30)
        self.search_entry.pack(side=tk.LEFT, padx=5)
        self.search_entry.bind('<KeyRelease>', self.search_files)

        ttk.Button(toolbar, text="Clear Search", command=self.clear_search).pack(side=tk.LEFT, padx=5)
        ttk.Button(toolbar, text="Delete Selected", command=self.delete_selected_files).pack(side=tk.RIGHT, padx=5)

        tree_container = ttk.Frame(files_frame)
        tree_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        vsb = ttk.Scrollbar(tree_container, orient="vertical")
        hsb = ttk.Scrollbar(tree_container, orient="horizontal")

        self.files_tree = ttk.Treeview(
            tree_container,
            columns=("path", "description", "type", "modified"),
            show="headings",
            selectmode="extended",
            yscrollcommand=vsb.set,
            xscrollcommand=hsb.set
        )

        vsb.config(command=self.files_tree.yview)
        hsb.config(command=self.files_tree.xview)

        self.files_tree.heading("path", text="File Path", command=lambda: self.sort_files("path"))
        self.files_tree.heading("description", text="Description", command=lambda: self.sort_files("description"))
        self.files_tree.heading("type", text="Type", command=lambda: self.sort_files("type"))
        self.files_tree.heading("modified", text="Date Modified", command=lambda: self.sort_files("modified"))

        self.files_tree.column("path", width=250)
        self.files_tree.column("description", width=200)
        self.files_tree.column("type", width=60)
        self.files_tree.column("modified", width=130)

        self.files_tree.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        vsb.grid(row=0, column=1, sticky=(tk.N, tk.S))
        hsb.grid(row=1, column=0, sticky=(tk.W, tk.E))

        tree_container.grid_rowconfigure(0, weight=1)
        tree_container.grid_columnconfigure(0, weight=1)

        self.files_tree.bind('<Double-1>', self.edit_file_cell)
        self.files_tree.bind('<Button-3>', self.show_file_context_menu)

    def setup_empty_folders_tab(self):
        empty_frame = ttk.Frame(self.notebook)
        self.notebook.add(empty_frame, text="Empty Folders")

        toolbar = ttk.Frame(empty_frame, padding="5")
        toolbar.pack(fill=tk.X)
        ttk.Label(toolbar, text="Empty folders in project (right-click to open)").pack(side=tk.LEFT, padx=5)
        ttk.Button(toolbar, text="Delete Selected", command=self.delete_empty_folders).pack(side=tk.RIGHT, padx=5)

        tree_container = ttk.Frame(empty_frame)
        tree_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        vsb = ttk.Scrollbar(tree_container, orient="vertical")
        hsb = ttk.Scrollbar(tree_container, orient="horizontal")

        self.empty_tree = ttk.Treeview(
            tree_container,
            columns=("path",),
            show="headings",
            selectmode="extended",
            yscrollcommand=vsb.set,
            xscrollcommand=hsb.set
        )

        vsb.config(command=self.empty_tree.yview)
        hsb.config(command=self.empty_tree.xview)

        self.empty_tree.heading("path", text="Empty Folder Path")
        self.empty_tree.column("path", width=600)

        self.empty_tree.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        vsb.grid(row=0, column=1, sticky=(tk.N, tk.S))
        hsb.grid(row=1, column=0, sticky=(tk.W, tk.E))

        tree_container.grid_rowconfigure(0, weight=1)
        tree_container.grid_columnconfigure(0, weight=1)

        self.empty_tree.bind('<Button-3>', self.show_empty_folder_context_menu)

    def reset_application(self):
        """Reset all data and UI to fresh state"""
        self.project_folder = None
        self.resources_folder = None
        self.json_path = None
        self.data = {
            "metadata": {},
            "folders": [],
            "files": [],
            "empty_folders": []
        }
        self.file_sort_column = None
        self.file_sort_reverse = False

        self.metadata_tree.delete(*self.metadata_tree.get_children())
        self.folders_tree.delete(*self.folders_tree.get_children())
        self.files_tree.delete(*self.files_tree.get_children())
        self.empty_tree.delete(*self.empty_tree.get_children())

        if hasattr(self, 'search_entry'):
            self.search_entry.delete(0, tk.END)

        self.status_label.config(text="Ready", foreground="green")

    def on_drop(self, event):
        folder_path = event.data.strip('{}')
        if os.path.isdir(folder_path):
            self.reset_application()
            self.project_folder = folder_path
            self.resources_folder = os.path.join(folder_path, "projectresources")

            if not os.path.exists(self.resources_folder):
                os.makedirs(self.resources_folder)

            self.json_path = os.path.join(self.resources_folder, "project_index.json")
            self.load_or_create_project()
        else:
            messagebox.showerror("Error", "Please drop a valid folder")

    def load_or_create_project(self):
        self.status_label.config(text="Loading project...", foreground="orange")
        self.root.update()

        if os.path.exists(self.json_path):
            try:
                with open(self.json_path, 'r', encoding='utf-8') as f:
                    loaded_data = json.load(f)
                    self.data["metadata"] = loaded_data.get("metadata", {})
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load existing JSON: {str(e)}")

        self.index_project()
        self.populate_ui()
        self.save_json()

        self.status_label.config(
            text=f"Project loaded: {os.path.basename(self.project_folder)}",
            foreground="green"
        )

    def index_project(self):
        self.data["folders"] = []
        self.data["files"] = []
        self.data["empty_folders"] = []

        for root, dirs, files in os.walk(self.project_folder):
            if any(part.startswith('.') for part in Path(root).parts):
                continue

            if root == self.resources_folder or root.startswith(self.resources_folder + os.sep):
                continue

            if root == self.project_folder:
                continue

            self.data["folders"].append({"path": root})

            visible_files = [f for f in files if not f.startswith('.')]
            visible_dirs = [d for d in dirs if not d.startswith('.')]

            if not visible_files and not visible_dirs:
                self.data["empty_folders"].append({"path": root})

            for file in files:
                if file.startswith('.'):
                    continue

                file_path = os.path.join(root, file)
                description = self.generate_description(file_path)
                file_type = Path(file_path).suffix.lower()

                try:
                    mod_time = os.path.getmtime(file_path)
                    mod_date = datetime.fromtimestamp(mod_time).strftime("%Y-%m-%d %H:%M:%S")
                except Exception:
                    mod_date = "Unknown"

                self.data["files"].append({
                    "path": file_path,
                    "description": description,
                    "type": file_type,
                    "modified": mod_date
                })

    def generate_description(self, file_path):
        """Generate description using only the filename"""
        return Path(file_path).stem

    def populate_ui(self):
        # Guarantee all default tags exist in data, even if JSON was missing them
        for tag in self.default_metadata_tags:
            if tag not in self.data["metadata"]:
                self.data["metadata"][tag] = ""

        # Populate Metadata Tree
        self.metadata_tree.delete(*self.metadata_tree.get_children())
        for tag, val in self.data["metadata"].items():
            if tag in self.default_metadata_tags:
                self.metadata_tree.insert("", tk.END, values=(tag, val), tags=('locked',))
            else:
                self.metadata_tree.insert("", tk.END, values=(tag, val))

        # Populate Folders
        self.folders_tree.delete(*self.folders_tree.get_children())
        for folder in self.data["folders"]:
            self.folders_tree.insert("", tk.END, values=(folder["path"],))

        # Populate Files
        self.files_tree.delete(*self.files_tree.get_children())
        for file in self.data["files"]:
            self.files_tree.insert("", tk.END, values=(
                file["path"],
                file["description"],
                file.get("type", ""),
                file.get("modified", "")
            ))

        # Populate Empty Folders
        self.empty_tree.delete(*self.empty_tree.get_children())
        for folder in self.data["empty_folders"]:
            self.empty_tree.insert("", tk.END, values=(folder["path"],))

    def search_files(self, event=None):
        """Filter files based on search query"""
        query = self.search_entry.get().lower()
        self.files_tree.delete(*self.files_tree.get_children())

        for file in self.data["files"]:
            if (query in file["path"].lower() or
                    query in file["description"].lower() or
                    query in file.get("type", "").lower()):
                self.files_tree.insert("", tk.END, values=(
                    file["path"],
                    file["description"],
                    file.get("type", ""),
                    file.get("modified", "")
                ))

    def clear_search(self):
        """Clear search and show all files"""
        self.search_entry.delete(0, tk.END)
        self.files_tree.delete(*self.files_tree.get_children())
        for file in self.data["files"]:
            self.files_tree.insert("", tk.END, values=(
                file["path"],
                file["description"],
                file.get("type", ""),
                file.get("modified", "")
            ))

    def sort_files(self, column):
        """Sort files by the selected column"""
        if self.file_sort_column == column:
            self.file_sort_reverse = not self.file_sort_reverse
        else:
            self.file_sort_column = column
            self.file_sort_reverse = False

        col_map = {"path": "path", "description": "description", "type": "type", "modified": "modified"}
        self.data["files"].sort(key=lambda x: x.get(col_map[column], ""), reverse=self.file_sort_reverse)
        self.clear_search()

    def open_file_or_folder(self, path):
        """Open a file or folder in the system's default application"""
        try:
            if platform.system() == 'Windows':
                os.startfile(path)
            elif platform.system() == 'Darwin':
                subprocess.Popen(['open', path])
            else:
                subprocess.Popen(['xdg-open', path])
        except Exception as e:
            messagebox.showerror("Error", f"Failed to open: {str(e)}")

    def show_file_context_menu(self, event):
        """Show context menu for files"""
        item = self.files_tree.identify_row(event.y)
        if item:
            self.files_tree.selection_set(item)
            file_path = self.files_tree.item(item, 'values')[0]
            menu = tk.Menu(self.root, tearoff=0)
            menu.add_command(label="Open File", command=lambda: self.open_file_or_folder(file_path))
            menu.add_command(label="Open Containing Folder",
                             command=lambda: self.open_file_or_folder(os.path.dirname(file_path)))
            menu.post(event.x_root, event.y_root)

    def show_folder_context_menu(self, event):
        """Show context menu for folders"""
        item = self.folders_tree.identify_row(event.y)
        if item:
            self.folders_tree.selection_set(item)
            folder_path = self.folders_tree.item(item, 'values')[0]
            menu = tk.Menu(self.root, tearoff=0)
            menu.add_command(label="Open Folder", command=lambda: self.open_file_or_folder(folder_path))
            menu.post(event.x_root, event.y_root)

    def show_empty_folder_context_menu(self, event):
        """Show context menu for empty folders"""
        item = self.empty_tree.identify_row(event.y)
        if item:
            self.empty_tree.selection_set(item)
            folder_path = self.empty_tree.item(item, 'values')[0]
            menu = tk.Menu(self.root, tearoff=0)
            menu.add_command(label="Open Folder", command=lambda: self.open_file_or_folder(folder_path))
            menu.post(event.x_root, event.y_root)

    def edit_folder_path(self, event):
        selection = self.folders_tree.selection()
        if not selection:
            return

        item = selection[0]
        column = self.folders_tree.identify_column(event.x)

        if column == '#1':
            old_path = self.folders_tree.item(item, 'values')[0]

            edit_win = tk.Toplevel(self.root)
            edit_win.title("Rename Folder Path")
            edit_win.geometry("600x120")
            edit_win.transient(self.root)
            edit_win.grab_set()

            ttk.Label(edit_win, text="New Path:").pack(pady=10, padx=10, anchor=tk.W)
            entry = ttk.Entry(edit_win, width=70)
            entry.pack(pady=5, padx=10, fill=tk.X)
            entry.insert(0, old_path)
            entry.select_range(0, tk.END)
            entry.focus()

            def save_rename():
                new_path = entry.get()
                if new_path != old_path:
                    for folder in self.data["folders"]:
                        if folder["path"] == old_path:
                            folder["path"] = new_path
                            break
                    self.folders_tree.item(item, values=(new_path,))
                    self.save_json()
                edit_win.destroy()

            btn_frame = ttk.Frame(edit_win)
            btn_frame.pack(pady=10)
            ttk.Button(btn_frame, text="Save", command=save_rename).pack(side=tk.LEFT, padx=5)
            ttk.Button(btn_frame, text="Cancel", command=edit_win.destroy).pack(side=tk.LEFT, padx=5)

            entry.bind('<Return>', lambda e: save_rename())
            entry.bind('<Escape>', lambda e: edit_win.destroy())

    def edit_file_cell(self, event):
        selection = self.files_tree.selection()
        if not selection:
            return

        item = selection[0]
        column = self.files_tree.identify_column(event.x)
        col_index = int(column.replace('#', '')) - 1

        if col_index not in [0, 1]:
            return

        values = list(self.files_tree.item(item, 'values'))
        old_value = values[col_index]

        edit_win = tk.Toplevel(self.root)
        edit_win.title("Edit Cell")
        edit_win.geometry("600x120")
        edit_win.transient(self.root)
        edit_win.grab_set()

        label_text = "File Path:" if col_index == 0 else "Description:"
        ttk.Label(edit_win, text=label_text).pack(pady=10, padx=10, anchor=tk.W)
        entry = ttk.Entry(edit_win, width=70)
        entry.pack(pady=5, padx=10, fill=tk.X)
        entry.insert(0, old_value)
        entry.select_range(0, tk.END)
        entry.focus()

        def save_edit():
            new_value = entry.get()
            values[col_index] = new_value
            self.files_tree.item(item, values=tuple(values))

            old_path = values[0] if col_index == 1 else old_value
            for file in self.data["files"]:
                if file["path"] == old_path:
                    if col_index == 0:
                        file["path"] = new_value
                    else:
                        file["description"] = new_value
                    break

            self.save_json()
            edit_win.destroy()

        btn_frame = ttk.Frame(edit_win)
        btn_frame.pack(pady=10)
        ttk.Button(btn_frame, text="Save", command=save_edit).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Cancel", command=edit_win.destroy).pack(side=tk.LEFT, padx=5)

        entry.bind('<Return>', lambda e: save_edit())
        entry.bind('<Escape>', lambda e: edit_win.destroy())

    def delete_selected_files(self):
        selection = self.files_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "No files selected")
            return

        if messagebox.askyesno("Confirm Delete", f"Delete {len(selection)} file(s) from disk?"):
            deleted_count = 0
            for item in selection:
                file_path = self.files_tree.item(item, 'values')[0]

                try:
                    if os.path.exists(file_path):
                        os.remove(file_path)
                        deleted_count += 1
                except Exception as e:
                    messagebox.showerror("Error", f"Failed to delete {file_path}: {str(e)}")
                    continue

                self.data["files"] = [f for f in self.data["files"] if f["path"] != file_path]
                self.files_tree.delete(item)

            self.save_json()
            messagebox.showinfo("Success", f"Deleted {deleted_count} file(s)")

    def delete_empty_folders(self):
        selection = self.empty_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "No folders selected")
            return

        if messagebox.askyesno("Confirm Delete", f"Delete {len(selection)} empty folder(s) from disk?"):
            deleted_count = 0
            for item in selection:
                folder_path = self.empty_tree.item(item, 'values')[0]

                try:
                    if os.path.exists(folder_path):
                        shutil.rmtree(folder_path)
                        deleted_count += 1
                except Exception as e:
                    messagebox.showerror("Error", f"Failed to delete {folder_path}: {str(e)}")
                    continue

                self.data["empty_folders"] = [f for f in self.data["empty_folders"] if f["path"] != folder_path]
                self.data["folders"] = [f for f in self.data["folders"] if f["path"] != folder_path]
                self.empty_tree.delete(item)

            self.save_json()
            messagebox.showinfo("Success", f"Deleted {deleted_count} folder(s)")

    def save_json(self):
        if self.json_path:
            try:
                with open(self.json_path, 'w', encoding='utf-8') as f:
                    json.dump(self.data, f, indent=2, ensure_ascii=False)
            except Exception as e:
                messagebox.showerror("Error", f"Failed to save JSON: {str(e)}")


# ============================================================================
# MAIN ENTRY POINT
# ============================================================================

if __name__ == "__main__":
    root = TkinterDnD.Tk()
    app = ProjectIndexer(root)
    root.mainloop()