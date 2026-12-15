import os
import tkinter as tk
from tkinter import messagebox
import customtkinter as ctk
from tkinterdnd2 import TkinterDnD, DND_FILES

# --- WinUI 3 Colors (Light, Dark) ---
C_BG = ("#f3f3f3", "#202020")
C_CARD_BG = ("#ffffff", "#2c2c2c")
C_CARD_BORDER = ("#e5e5e5", "#383838")
C_DROP_BG = ("#f9f9f9", "#272727")
C_DROP_BORDER = ("#cccccc", "#444444")
C_DROP_HOVER_BG = ("#f0f4f9", "#323232")
C_DROP_HOVER_BORDER = ("#0067c0", "#60cdff")
C_TEXT_PRIMARY = ("#1a1a1a", "#ffffff")
C_TEXT_SECONDARY = ("#666666", "#aaaaaa")
C_ACCENT = ("#0067c0", "#60cdff")
C_BTN_TEXT = ("white", "black")
C_BTN_HOVER = ("#005a9e", "#4cbbf2")
C_INPUT_BG = ("#ffffff", "#323232")

# --- CustomTkinter DnD Wrapper ---
class CTkDnD(ctk.CTk, TkinterDnD.DnDWrapper):
    """A wrapper class combining CustomTkinter and TkinterDnD2"""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.TkdndVersion = TkinterDnD._require(self)

class RenameApp(CTkDnD):
    def __init__(self):
        super().__init__()
        
        # 1. Apply Window Settings
        self.title("File Renamer App")
        self.geometry("660x640")
        self.configure(fg_color=C_BG)
        
        self.files_to_rename = []
        
        # 2. Set global fonts for WinUI 3 feel
        self.font_title = ctk.CTkFont(family="Segoe UI", size=20, weight="bold")
        self.font_normal = ctk.CTkFont(family="Segoe UI", size=13)
        self.font_drop = ctk.CTkFont(family="Segoe UI", size=14, weight="bold")
        self.font_status = ctk.CTkFont(family="Segoe UI", size=12)
        
        self.init_ui()
        
        # 3. Apply default theme
        ctk.set_appearance_mode("Dark")
        self.theme_combo.set("Dark")

    def init_ui(self):
        # Container padding
        main_frame = ctk.CTkFrame(self, fg_color="transparent")
        main_frame.pack(fill="both", expand=True, padx=25, pady=20)

        # --- Top Header ---
        header_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        header_frame.pack(fill="x", pady=(0, 15))

        title_lbl = ctk.CTkLabel(header_frame, text="File Renamer App", font=self.font_title, text_color=C_TEXT_PRIMARY)
        title_lbl.pack(side="left")

        self.theme_combo = ctk.CTkOptionMenu(
            header_frame, 
            values=["Dark", "Light"], 
            command=self.change_theme,
            font=self.font_normal,
            width=90,
            fg_color=C_INPUT_BG,
            button_color=C_INPUT_BG,
            button_hover_color=C_DROP_HOVER_BG,
            text_color=C_TEXT_PRIMARY
        )
        self.theme_combo.pack(side="right")

        # --- Main Card Surface ---
        card = ctk.CTkFrame(
            main_frame, 
            fg_color=C_CARD_BG, 
            border_width=1, 
            border_color=C_CARD_BORDER,
            corner_radius=8
        )
        card.pack(fill="both", expand=True, pady=5)

        # --- Drop Zone ---
        self.drop_frame = ctk.CTkFrame(
            card, 
            fg_color=C_DROP_BG, 
            border_width=2, 
            border_color=C_DROP_BORDER,
            corner_radius=8
        )
        self.drop_frame.pack(fill="x", padx=20, pady=(20, 10), ipady=30)
        
        self.drop_label = ctk.CTkLabel(
            self.drop_frame, 
            text="Drop files or folders here", 
            font=self.font_drop, 
            text_color=C_TEXT_SECONDARY
        )
        self.drop_label.pack(expand=True)

        # Drag and drop bindings to the main window
        self.drop_target_register(DND_FILES)
        self.dnd_bind('<<Drop>>', self.handle_drop)
        
        # Hover effects for drop zone
        self.drop_frame.bind("<Enter>", lambda e: self.drop_frame.configure(fg_color=C_DROP_HOVER_BG, border_color=C_DROP_HOVER_BORDER))
        self.drop_frame.bind("<Leave>", lambda e: self.drop_frame.configure(fg_color=C_DROP_BG, border_color=C_DROP_BORDER))

        # --- Status Label ---
        self.lbl_status = ctk.CTkLabel(card, text="No files or folders selected.", font=self.font_status, text_color=C_ACCENT)
        self.lbl_status.pack(pady=(0, 15))

        # --- Radio Option Buttons ---
        radio_frame = ctk.CTkFrame(card, fg_color="transparent")
        radio_frame.pack(pady=(0, 15))

        self.radio_var = tk.StringVar(value="append")
        
        self.radio_append = ctk.CTkRadioButton(
            radio_frame, 
            text="Append", 
            variable=self.radio_var, 
            value="append",
            command=self.update_label,
            font=self.font_normal,
            text_color=C_TEXT_PRIMARY,
            fg_color=C_ACCENT,
            hover_color=C_BTN_HOVER
        )
        self.radio_append.pack(side="left", padx=8)

        self.radio_prepend = ctk.CTkRadioButton(
            radio_frame, 
            text="Prepend", 
            variable=self.radio_var, 
            value="prepend",
            command=self.update_label,
            font=self.font_normal,
            text_color=C_TEXT_PRIMARY,
            fg_color=C_ACCENT,
            hover_color=C_BTN_HOVER
        )
        self.radio_prepend.pack(side="left", padx=8)

        self.radio_replace = ctk.CTkRadioButton(
            radio_frame,
            text="Find & Replace",
            variable=self.radio_var,
            value="replace",
            command=self.update_label,
            font=self.font_normal,
            text_color=C_TEXT_PRIMARY,
            fg_color=C_ACCENT,
            hover_color=C_BTN_HOVER
        )
        self.radio_replace.pack(side="left", padx=8)

        self.radio_replace_path = ctk.CTkRadioButton(
            radio_frame,
            text="Replace in Path",
            variable=self.radio_var,
            value="replace_path",
            command=self.update_label,
            font=self.font_normal,
            text_color=C_TEXT_PRIMARY,
            fg_color=C_ACCENT,
            hover_color=C_BTN_HOVER
        )
        self.radio_replace_path.pack(side="left", padx=8)

        # --- Append/Prepend Input ---
        self.input_frame = ctk.CTkFrame(card, fg_color="transparent")
        self.input_frame.pack(pady=(0, 20))

        self.lbl_input = ctk.CTkLabel(self.input_frame, text="Suffix to append:", font=self.font_normal, text_color=C_TEXT_PRIMARY)
        self.lbl_input.pack(pady=(0, 5))

        self.entry_suffix = ctk.CTkEntry(
            self.input_frame,
            placeholder_text="Enter text here...",
            width=340,
            height=35,
            font=self.font_normal,
            fg_color=C_INPUT_BG,
            border_color=C_CARD_BORDER,
            text_color=C_TEXT_PRIMARY
        )
        self.entry_suffix.pack()

        # --- Find/Replace (Filename) Inputs ---
        self.replace_frame = ctk.CTkFrame(card, fg_color="transparent")

        self.lbl_find = ctk.CTkLabel(self.replace_frame, text="Text to find (filename):", font=self.font_normal, text_color=C_TEXT_PRIMARY)
        self.lbl_find.pack(pady=(0, 5))

        self.entry_find = ctk.CTkEntry(
            self.replace_frame,
            placeholder_text="Enter text to find...",
            width=340,
            height=35,
            font=self.font_normal,
            fg_color=C_INPUT_BG,
            border_color=C_CARD_BORDER,
            text_color=C_TEXT_PRIMARY
        )
        self.entry_find.pack(pady=(0, 10))

        self.lbl_replace = ctk.CTkLabel(self.replace_frame, text="Replace with:", font=self.font_normal, text_color=C_TEXT_PRIMARY)
        self.lbl_replace.pack(pady=(0, 5))

        self.entry_replace = ctk.CTkEntry(
            self.replace_frame,
            placeholder_text="Enter replacement text...",
            width=340,
            height=35,
            font=self.font_normal,
            fg_color=C_INPUT_BG,
            border_color=C_CARD_BORDER,
            text_color=C_TEXT_PRIMARY
        )
        self.entry_replace.pack(pady=(0, 20))

        # --- Find/Replace (Filepath) Inputs ---
        self.path_replace_frame = ctk.CTkFrame(card, fg_color="transparent")

        self.lbl_path_find = ctk.CTkLabel(self.path_replace_frame, text="Path text to find:", font=self.font_normal, text_color=C_TEXT_PRIMARY)
        self.lbl_path_find.pack(pady=(0, 5))

        self.entry_path_find = ctk.CTkEntry(
            self.path_replace_frame,
            placeholder_text="Enter path text to find...",
            width=340,
            height=35,
            font=self.font_normal,
            fg_color=C_INPUT_BG,
            border_color=C_CARD_BORDER,
            text_color=C_TEXT_PRIMARY
        )
        self.entry_path_find.pack(pady=(0, 10))

        self.lbl_path_replace = ctk.CTkLabel(self.path_replace_frame, text="Replace path text with:", font=self.font_normal, text_color=C_TEXT_PRIMARY)
        self.lbl_path_replace.pack(pady=(0, 5))

        self.entry_path_replace = ctk.CTkEntry(
            self.path_replace_frame,
            placeholder_text="Enter replacement path text...",
            width=340,
            height=35,
            font=self.font_normal,
            fg_color=C_INPUT_BG,
            border_color=C_CARD_BORDER,
            text_color=C_TEXT_PRIMARY
        )
        self.entry_path_replace.pack(pady=(0, 20))

        # --- Run Button ---
        self.btn_run = ctk.CTkButton(
            card, 
            text="Rename Files", 
            command=self.process_rename,
            width=340,
            height=40,
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            fg_color=C_ACCENT,
            text_color=C_BTN_TEXT,
            hover_color=C_BTN_HOVER,
            corner_radius=4
        )
        self.btn_run.pack(pady=(0, 20))

    def change_theme(self, choice):
        ctk.set_appearance_mode(choice)

    def update_label(self):
        mode = self.radio_var.get()
        self.input_frame.pack_forget()
        self.replace_frame.pack_forget()
        self.path_replace_frame.pack_forget()

        if mode == "replace":
            self.replace_frame.pack(pady=(0, 20), before=self.btn_run)
        elif mode == "replace_path":
            self.path_replace_frame.pack(pady=(0, 20), before=self.btn_run)
        elif mode == "prepend":
            self.input_frame.pack(pady=(0, 20), before=self.btn_run)
            self.lbl_input.configure(text="Prefix to prepend:")
        else:
            self.input_frame.pack(pady=(0, 20), before=self.btn_run)
            self.lbl_input.configure(text="Suffix to append:")

    def handle_drop(self, event):
        self.files_to_rename = []
        
        # TkinterDnD passes a space-separated string; Tkinter's splitlist handles paths with spaces perfectly.
        dropped_paths = self.tk.splitlist(event.data)

        for path in dropped_paths:
            if os.path.isdir(path):
                for filename in os.listdir(path):
                    full_path = os.path.join(path, filename)
                    if os.path.isfile(full_path):
                        self.files_to_rename.append(full_path)
            elif os.path.isfile(path):
                self.files_to_rename.append(path)

        if self.files_to_rename:
            self.lbl_status.configure(text=f"Loaded {len(self.files_to_rename)} file(s) ready to rename.")
        else:
            self.lbl_status.configure(text="No valid files found in drop selection.")

    def process_rename(self):
        text_str = self.entry_suffix.get()
        mode = self.radio_var.get()

        if mode == "replace":
            find_text = self.entry_find.get()
            replacement_text = self.entry_replace.get()
        elif mode == "replace_path":
            find_text = self.entry_path_find.get()
            replacement_text = self.entry_path_replace.get()
        else:
            find_text = ""
            replacement_text = ""

        if not self.files_to_rename:
            messagebox.showwarning("Warning", "Please drop files or a folder first!")
            return

        if mode in ("replace", "replace_path") and not find_text:
            messagebox.showwarning("Warning", "Please enter text to find.")
            return

        if mode not in ("replace", "replace_path") and not text_str:
            reply = messagebox.askyesno("Wait", "The string is empty. Continue anyway?")
            if not reply:
                return

        try:
            count = 0
            failed_files = []

            for full_path in self.files_to_rename:
                if os.path.exists(full_path):
                    folder, filename = os.path.split(full_path)
                    name, ext = os.path.splitext(filename)

                    if mode == "replace_path":
                        new_path = full_path.replace(find_text, replacement_text)
                        if new_path == full_path:
                            continue
                        parent_dir = os.path.dirname(new_path)
                        if parent_dir:
                            os.makedirs(parent_dir, exist_ok=True)
                    else:
                        if mode == "replace":
                            new_name = f"{name.replace(find_text, replacement_text)}{ext}"
                        elif mode == "append":
                            new_name = f"{name}{text_str}{ext}"
                        else:
                            new_name = f"{text_str}{name}{ext}"
                        new_path = os.path.join(folder, new_name)

                    try:
                        os.rename(full_path, new_path)
                        count += 1
                    except Exception as e:
                        # Capture the specific error along with the filename
                        failed_files.append(f"• {filename}: {type(e).__name__} - {e}")

            if failed_files:
                # Cap the error display at 10 items to prevent the dialog from going off-screen
                error_list = "\n".join(failed_files[:10])
                if len(failed_files) > 10:
                    error_list += f"\n...and {len(failed_files) - 10} more."
                    
                messagebox.showwarning(
                    "Completed with Warnings",
                    f"Renamed {count} files.\nFailed to rename {len(failed_files)} file(s):\n\n{error_list}"
                )
            else:
                messagebox.showinfo("Success", f"Renamed {count} files successfully!")

            # Reset queue
            self.files_to_rename = []
            self.lbl_status.configure(text="No files or folders selected.")
            self.entry_suffix.delete(0, tk.END)
            self.entry_find.delete(0, tk.END)
            self.entry_replace.delete(0, tk.END)
            self.entry_path_find.delete(0, tk.END)
            self.entry_path_replace.delete(0, tk.END)

        except Exception as e:
            messagebox.showerror("Error", f"An error occurred: {e}")

if __name__ == "__main__":
    # Ensure High DPI scaling is enabled for Windows (WinUI 3 crispness)
    ctk.set_widget_scaling(1.0)
    ctk.set_window_scaling(1.0)
    
    app = RenameApp()
    app.mainloop()
