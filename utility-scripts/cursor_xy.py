import tkinter as tk
from tkinter import filedialog, messagebox
import pyautogui
from pynput import mouse, keyboard
import time
import os
import sys
import threading

is_recording = False
record_keystrokes_enabled = True  # NEW: Global flag for toggling keystrokes
last_action_time = 0
recorded_actions = 0
saved_filepath = ""

# Track the exact start location and time of a click
drag_start_pos = None
drag_start_time = 0

def update_coordinates():
    """Continuously update the on-screen coordinates."""
    x, y = pyautogui.position()
    coord_label.config(text=f"X: {x:4d}   Y: {y:4d}")
    root.after(50, update_coordinates)

def write_to_console(text):
    """Safely write new code lines to the UI text console."""
    def _write():
        console.insert(tk.END, text + "\n")
        console.see(tk.END) # Auto-scroll to the bottom
    root.after(0, _write)

def clear_console():
    """Clear all text in the console."""
    console.delete("1.0", tk.END)
    status_label.config(text="Console cleared.")

def on_click(x, y, button, pressed):
    """Fired globally whenever the mouse is clicked or released."""
    global is_recording, last_action_time, recorded_actions, drag_start_pos, drag_start_time
    
    if not is_recording:
        return
        
    current_time = time.time()
    
    # Determine button name
    btn_name = 'left'
    if button == mouse.Button.right:
        btn_name = 'right'
    elif button == mouse.Button.middle:
        btn_name = 'middle'

    if pressed:
        # Mouse pressed down: Save the start coordinates and time
        drag_start_pos = (x, y)
        drag_start_time = current_time
    else:
        # Mouse released: Calculate if it was a click or a drag
        if drag_start_pos is None:
            return
            
        start_x, start_y = drag_start_pos
        drag_duration = current_time - drag_start_time
        
        # Calculate delay from the release of the LAST action to the start of THIS action
        delay = 0 if recorded_actions == 0 else drag_start_time - last_action_time
        last_action_time = current_time # Update for the next action calculation
        recorded_actions += 1
        
        code_lines = ""
        if delay > 0:
            code_lines += f"time.sleep({delay:.2f})\n"

        # If the mouse moved less than 3 pixels, consider it a normal click
        if abs(start_x - x) <= 3 and abs(start_y - y) <= 3:
            code_lines += f"pyautogui.click(x={start_x}, y={start_y}, button='{btn_name}')"
            action_text = f"click at ({start_x}, {start_y})"
        else:
            # It's a drag! Move to the start point, then drag to the end point.
            code_lines += f"pyautogui.moveTo(x={start_x}, y={start_y})\n"
            
            # PyAutoGUI needs a minimum duration for dragTo to work properly
            safe_duration = max(drag_duration, 0.2) 
            code_lines += f"pyautogui.dragTo(x={x}, y={y}, duration={safe_duration:.2f}, button='{btn_name}')"
            action_text = f"drag to ({x}, {y})"
            
        write_to_console(code_lines)
        root.after(0, lambda b=btn_name, a=action_text: status_label.config(text=f"Recorded: {b} {a}"))
        
        # Reset the drag start position
        drag_start_pos = None

def on_press(key):
    """Fired globally whenever a key is pressed."""
    global is_recording, last_action_time, recorded_actions, record_keystrokes_enabled

    # NEW: Now checks if both recording is active AND keystroke recording is enabled
    if not is_recording or not record_keystrokes_enabled:
        return

    current_time = time.time()
    
    # Calculate delay since last action (mouse OR keyboard)
    delay = 0 if recorded_actions == 0 else current_time - last_action_time

    # Determine PyAutoGUI compatible key string
    try:
        key_str = key.char # Regular characters
    except AttributeError:
        key_str = key.name # Special keys like space, enter, shift
        
        # Standardize left/right modifier keys for PyAutoGUI
        if key_str:
            key_str = key_str.replace('_l', '').replace('_r', '')

    if not key_str:
        return

    # Escape apostrophes and backslashes so they don't break the Python string formatting
    escaped_key_str = key_str.replace('\\', '\\\\').replace("'", "\\'")

    last_action_time = current_time
    recorded_actions += 1

    code_lines = ""
    if delay > 0:
        code_lines += f"time.sleep({delay:.2f})\n"

    code_lines += f"pyautogui.press('{escaped_key_str}')"
    
    write_to_console(code_lines)
    root.after(0, lambda k=key_str: status_label.config(text=f"Recorded: keypress '{k}'"))

# Start the background mouse and keyboard listeners
mouse_listener = mouse.Listener(on_click=on_click)
mouse_listener.start()

keyboard_listener = keyboard.Listener(on_press=on_press)
keyboard_listener.start()

def toggle_record():
    """Start or stop the recording process."""
    global is_recording, last_action_time, recorded_actions, drag_start_pos
    
    if not is_recording:
        is_recording = True
        recorded_actions = 0
        drag_start_pos = None
        last_action_time = time.time()
        
        record_btn.config(text="Stop Recording", fg="red")
        status_label.config(text="Recording... Click, drag, and type anywhere!")
    else:
        is_recording = False
        record_btn.config(text="Start Recording", fg="black")
        status_label.config(text=f"Stopped. {recorded_actions} actions saved.")

def save_script():
    """Extract the raw actions and save them as a .txt file."""
    global saved_filepath
    script_content = console.get("1.0", tk.END).strip()
    
    if not script_content:
        status_label.config(text="Nothing to save! Record or write actions first.")
        return
        
    filepath = filedialog.asksaveasfilename(
        defaultextension=".txt",
        initialfile="macro_actions.txt",
        title="Save Macro Script",
        filetypes=[("Text Files", "*.txt"), ("All Files", "*.*")]
    )
    
    if not filepath: 
        return
        
    try:
        with open(filepath, "w") as f:
            f.write(script_content)
        saved_filepath = filepath
        short_name = os.path.basename(filepath)
        status_label.config(text=f"Saved: {short_name}")
    except Exception as e:
        status_label.config(text="Error saving file!")

def load_script():
    """Load a previously saved .txt file back into the console."""
    global saved_filepath
    filepath = filedialog.askopenfilename(
        title="Load Macro Script",
        filetypes=[("Text Files", "*.txt"), ("All Files", "*.*")]
    )
    
    if not filepath:
        return
        
    try:
        with open(filepath, "r") as f:
            content = f.read()
            
        console.delete("1.0", tk.END)
        console.insert(tk.END, content)
        if not content.endswith("\n"):
            console.insert(tk.END, "\n")
            
        saved_filepath = filepath
        short_name = os.path.basename(filepath)
        status_label.config(text=f"Loaded: {short_name}")
    except Exception as e:
        status_label.config(text="Error loading file!")

def play_script():
    """Execute the script line by line in a background thread."""
    script_content = console.get("1.0", tk.END).strip()
    
    if not script_content:
        status_label.config(text="Nothing to play! Load or record a script.")
        return
        
    try:
        loops = int(loop_var.get())
    except ValueError:
        loops = 1
        loop_var.set("1")
        
    # Prevent multiple playbacks running simultaneously
    play_btn.config(state=tk.DISABLED)
    record_btn.config(state=tk.DISABLED)
    
    def playback_worker():
        # Using a small delay before playback so user can release the mouse if needed
        root.after(0, lambda: status_label.config(text="Starting playback in 2 seconds..."))
        time.sleep(2)
        
        # Read lines, ignoring empty spaces
        lines = [line.strip() for line in script_content.splitlines() if line.strip()]
        
        for i in range(loops):
            for idx, line in enumerate(lines):
                # Update indicator to show current step
                root.after(0, lambda l=line, it=i+1, tot=loops, st=idx+1, tot_st=len(lines):
                           status_label.config(text=f"Loop {it}/{tot} | Step {st}/{tot_st}: {l}"))
                try:
                    # Execute the line within the global namespace
                    exec(line, globals())
                except Exception as e:
                    print(f"Error executing line: {line}\n{e}")
                    
        # When finished, trigger the UI reset and message box
        root.after(0, playback_finished)

    # Run in a separate daemon thread to keep UI responsive
    threading.Thread(target=playback_worker, daemon=True).start()

def playback_finished():
    """Reset buttons and display the completion box."""
    status_label.config(text="Playback finished.")
    play_btn.config(state=tk.NORMAL)
    record_btn.config(state=tk.NORMAL)
    messagebox.showinfo("Complete", "Macro playback has finished successfully!")

def update_keystroke_pref():
    """NEW: Updates the global variable when the checkbox is toggled."""
    global record_keystrokes_enabled
    record_keystrokes_enabled = record_keys_var.get()

# --- UI Setup ---
root = tk.Tk()
root.title("Macro Recorder Studio")
root.geometry("450x680") 
root.attributes("-topmost", True)

coord_label = tk.Label(root, font=("Consolas", 18, "bold"), fg="blue")
coord_label.pack(pady=10)

status_label = tk.Label(root, text="Ready to record", fg="gray")
status_label.pack(pady=5)

# Main Buttons Frame
btn_frame = tk.Frame(root)
btn_frame.pack(fill=tk.X, padx=20, pady=5)

record_btn = tk.Button(btn_frame, text="Start Recording", font=("Arial", 10, "bold"), command=toggle_record)
record_btn.pack(fill=tk.X, pady=(0, 5))

# NEW: Keystroke Toggle Checkbox
record_keys_var = tk.BooleanVar(value=True)
keys_check = tk.Checkbutton(btn_frame, text="Record Keystrokes", variable=record_keys_var, command=update_keystroke_pref)
keys_check.pack(fill=tk.X, pady=(0, 5))

# Save/Load Sub-Frame
file_frame = tk.Frame(btn_frame)
file_frame.pack(fill=tk.X, pady=2)

save_btn = tk.Button(file_frame, text="Save (.txt)", command=save_script)
save_btn.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 2))

load_btn = tk.Button(file_frame, text="Load (.txt)", command=load_script)
load_btn.pack(side=tk.RIGHT, expand=True, fill=tk.X, padx=(2, 0))

# Playback Sub-Frame
play_frame = tk.Frame(btn_frame)
play_frame.pack(fill=tk.X, pady=(10, 2))

loop_label = tk.Label(play_frame, text="Loops:")
loop_label.pack(side=tk.LEFT)

loop_var = tk.StringVar(value="1")
loop_spin = tk.Spinbox(play_frame, from_=1, to=10000, textvariable=loop_var, width=5)
loop_spin.pack(side=tk.LEFT, padx=5)

play_btn = tk.Button(play_frame, text="▶ Play Script", font=("Arial", 10, "bold"), fg="green", command=play_script)
play_btn.pack(side=tk.RIGHT, expand=True, fill=tk.X, padx=(5, 0))

# Console Frame Header
console_header = tk.Frame(root)
console_header.pack(fill=tk.X, padx=15, pady=(10, 0))

console_label = tk.Label(console_header, text="Script Editor:", font=("Arial", 9, "bold"))
console_label.pack(side=tk.LEFT)

clear_btn = tk.Button(console_header, text="Clear", font=("Arial", 8), command=clear_console)
clear_btn.pack(side=tk.RIGHT)

# Console Frame
console_frame = tk.Frame(root)
console_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=(2, 15))

scrollbar = tk.Scrollbar(console_frame)
scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

console = tk.Text(console_frame, yscrollcommand=scrollbar.set, bg="#1e1e1e", fg="#d4d4d4", font=("Consolas", 10), padx=5, pady=5)
console.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
scrollbar.config(command=console.yview)

# Start and run
update_coordinates()
root.mainloop()
