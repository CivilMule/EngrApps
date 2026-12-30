import tkinter as tk
from tkinter import messagebox
try:
    from tkinterdnd2 import DND_FILES, TkinterDnD
except ImportError:
    print("Error: tkinterdnd2 is not installed. Please run: pip install tkinterdnd2")
    exit()

import xml.etree.ElementTree as ET
try:
    from pypdf import PdfReader
except ImportError:
    print("Error: pypdf is not installed. Please run: pip install pypdf")
    exit()

import os
import re

def generate_proposed_name(original_name, tooltip):
    """Generates a logical snake_case name based on the tooltip/question or original name."""
    source_text = tooltip if tooltip and len(tooltip) > 3 else original_name
    if not source_text:
        source_text = "unknown_field"
        
    # Remove non-alphanumeric characters and replace spaces with underscores
    clean_text = re.sub(r'[^a-zA-Z0-9\s]', '', str(source_text).strip())
    proposed = '_'.join(clean_text.split())
    
    # Capitalize words for better readability (Camel_Snake_Case)
    proposed = '_'.join(word.capitalize() for word in proposed.split('_'))
    
    # Truncate to a reasonable variable name length (e.g., 50 chars)
    return proposed[:50].strip('_')

def extract_fields_to_xml(pdf_path):
    try:
        reader = PdfReader(pdf_path)
        fields = reader.get_fields()
        
        if not fields:
            messagebox.showinfo("No Fields", "No form fields found in the PDF.")
            return

        # Create XML structure
        root = ET.Element("PDF_Form_Fields")
        root.set("filename", os.path.basename(pdf_path))

        for field_name, field_data in fields.items():
            field_elem = ET.SubElement(root, "Field")
            
            # Original Field Name
            name_elem = ET.SubElement(field_elem, "Original_Name")
            name_elem.text = str(field_name)
            
            # Associated Question / Tooltip (/TU)
            tooltip = field_data.get('/TU', '')
            tooltip_elem = ET.SubElement(field_elem, "Associated_Question")
            tooltip_elem.text = str(tooltip)
            
            # Proposed Logical Name
            proposed_elem = ET.SubElement(field_elem, "Proposed_Name")
            proposed_elem.text = generate_proposed_name(field_name, tooltip)
            
            # Field Type
            type_elem = ET.SubElement(field_elem, "Type")
            type_elem.text = str(field_data.get('/FT', 'Unknown'))
            
            # Field Value (if any is pre-filled)
            value_elem = ET.SubElement(field_elem, "Value")
            value_elem.text = str(field_data.get('/V', ''))

        tree = ET.ElementTree(root)
        
        # Save XML in the same directory as the PDF
        xml_path = os.path.splitext(pdf_path)[0] + "_mapped_fields.xml"
        
        # Format the XML (indentation)
        ET.indent(tree, space="    ", level=0)
        tree.write(xml_path, encoding="utf-8", xml_declaration=True)
        
        messagebox.showinfo("Success", f"XML exported successfully to:\n{xml_path}")
        
    except Exception as e:
        messagebox.showerror("Error", f"An error occurred:\n{str(e)}")

def drop(event):
    file_path = event.data
    if file_path.startswith('{') and file_path.endswith('}'):
        file_path = file_path[1:-1]
        
    if file_path.lower().endswith('.pdf'):
        extract_fields_to_xml(file_path)
    else:
        messagebox.showwarning("Invalid File", "Please drop a valid .pdf file.")

def main():
    root = TkinterDnD.Tk()
    root.title("PDF Field Mapper")
    root.geometry("450x250")
    root.configure(bg="#f4f4f4")

    lbl = tk.Label(
        root, 
        text="📄 Drag and Drop a PDF here\n\nScript will extract original names\nand generate logical proposed names.", 
        bg="#f4f4f4", 
        font=("Helvetica", 12),
        justify="center"
    )
    lbl.pack(expand=True, fill=tk.BOTH, padx=20, pady=20)

    root.drop_target_register(DND_FILES)
    root.dnd_bind('<<Drop>>', drop)

    root.mainloop()

if __name__ == '__main__':
    main()
