import os
import shutil
from datetime import datetime
import tkinter as tk
from tkinter import messagebox
from tkinterdnd2 import TkinterDnD, DND_FILES

def process_drop(event):
    # TkinterDnD sometimes wraps paths with spaces in curly braces
    dropped_path = event.data.strip('{}')
    
    if not os.path.isdir(dropped_path):
        messagebox.showerror("Error", "Please drop a valid folder, not a file.")
        return

    try:
        sandbox_folder(dropped_path)
    except Exception as e:
        messagebox.showerror("Error", f"Failed to sandbox folder:\n{str(e)}")

def sandbox_folder(original_path):
    # Get the parent directory and the original folder name
    parent_dir = os.path.dirname(original_path)
    original_name = os.path.basename(original_path)
    
    # Generate the timestamp
    timestamp = datetime.now().strftime("%Y-%m-%d %H-%M-%S")
    
    # Create the new folder name
    new_name = f"Sandboxed ({timestamp}) - {original_name}"
    new_path = os.path.join(parent_dir, new_name)
    
    # Update UI to show processing
    status_label.config(text=f"Copying to:\n{new_name}...", fg="blue")
    root.update()
    
    # Copy the folder
    shutil.copytree(original_path, new_path)
    
    # Update UI on success
    status_label.config(text=f"Success! Folder sandboxed as:\n{new_name}", fg="green")

# Initialize the TkinterDnD window
root = TkinterDnD.Tk()
root.title("Folder Sandboxer")
root.geometry("450x250")
root.configure(bg="#f0f0f0")

# Create UI elements
title_label = tk.Label(
    root, 
    text="Folder Sandboxer", 
    font=("Helvetica", 16, "bold"),
    bg="#f0f0f0"
)
title_label.pack(pady=(20, 10))

drop_frame = tk.Frame(root, width=350, height=100, bg="#e0e0e0", bd=2, relief="groove")
drop_frame.pack(pady=10, padx=20, fill="both", expand=True)
drop_frame.pack_propagate(False)

drop_label = tk.Label(
    drop_frame, 
    text="Drag and Drop a Folder Here", 
    font=("Helvetica", 12),
    bg="#e0e0e0"
)
drop_label.pack(expand=True)

status_label = tk.Label(
    root, 
    text="Waiting for folder...", 
    font=("Helvetica", 10),
    bg="#f0f0f0",
    wraplength=400
)
status_label.pack(pady=(0, 20))

# Register the drop frame and root for drag-and-drop events
root.drop_target_register(DND_FILES)
root.dnd_bind('<<Drop>>', process_drop)

# Start the application
root.mainloop()
