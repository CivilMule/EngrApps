import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image

def create_gif():
    root = tk.Tk()
    root.withdraw()

    # 1. Prompt the user to select the screenshots
    file_paths = filedialog.askopenfilenames(
        title="Step 1: Select Screenshots (Hold Ctrl/Cmd to select multiple)",
        filetypes=[("Image Files", "*.png *.jpg *.jpeg *.bmp")]
    )

    if not file_paths:
        print("No files selected. Exiting.")
        return

    # Sort the files to keep them in alphabetical/chronological order
    # Converting to a standard list to ensure consistency
    file_paths = list(file_paths)
    file_paths.sort()

    # 2. Prompt the user to choose where to save the new GIF
    save_path = filedialog.asksaveasfilename(
        title="Step 2: Save GIF As...",
        defaultextension=".gif",
        filetypes=[("GIF Files", "*.gif")]
    )

    if not save_path:
        print("No save location selected. Exiting.")
        return

    # 3. Process the images and create the GIF
    try:
        print(f"Loading {len(file_paths)} images...")
        
        images = []
        for f in file_paths:
            # Using 'with' safely opens the file and closes it immediately after reading.
            with Image.open(f) as img:
                # Converting to RGB standardizes the color profile so Pillow doesn't 
                # crash or truncate if you mix PNGs (RGBA) and JPGs (RGB). 
                # This also forces the image data to fully load into memory.
                images.append(img.convert("RGB"))

        # 2 seconds per frame (2000 milliseconds)
        frame_duration = 2000 

        print(f"Generating GIF with {len(images)} frames...")
        
        # Save the GIF
        images[0].save(
            save_path,
            save_all=True,
            append_images=images[1:],
            optimize=False,
            duration=frame_duration,
            loop=0
        )
        
        print(f"Success! GIF saved to {save_path}")
        messagebox.showinfo("Success", f"GIF created successfully with {len(images)} frames!\nSaved at: {save_path}")
        
    except Exception as e:
        print(f"Error creating GIF: {e}")
        messagebox.showerror("Error", f"An error occurred while creating the GIF:\n{e}")

if __name__ == "__main__":
    create_gif()