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
            
            # Field Name
            name_elem = ET.SubElement(field_elem, "Original_Name")
            name_elem.text = str(field_name)
            
            # Field Type
            type_elem = ET.SubElement(field_elem, "Type")
            type_elem.text = str(field_data.get('/FT', 'Unknown'))
            
            # Field Value (if any is pre-filled)
            value_elem = ET.SubElement(field_elem, "Value")
            value_elem.text = str(field_data.get('/V', ''))

        tree = ET.ElementTree(root)
        
        # Save XML in the same directory as the PDF
        xml_path = os.path.splitext(pdf_path)[0] + "_original_fields.xml"
        
        # Format the XML (indentation)
        ET.indent(tree, space="    ", level=0)
        tree.write(xml_path, encoding="utf-8", xml_declaration=True)
        
        messagebox.showinfo("Success", f"XML exported successfully to:\n{xml_path}")
        
    except Exception as e:
        messagebox.showerror("Error", f"An error occurred:\n{str(e)}")

def drop(event):
    # TkinterDnD often wraps paths with spaces in curly braces {}
    file_path = event.data
    if file_path.startswith('{') and file_path.endswith('}'):
        file_path = file_path[1:-1]
        
    if file_path.lower().endswith('.pdf'):
        extract_fields_to_xml(file_path)
    else:
        messagebox.showwarning("Invalid File", "Please drop a valid .pdf file.")

def main():
    # Initialize the drag-and-drop capable Tkinter window
    root = TkinterDnD.Tk()
    root.title("PDF Form Field to XML Extractor")
    root.geometry("450x250")
    root.configure(bg="#f4f4f4")

    # Add UI Label
    lbl = tk.Label(
        root, 
        text="📄 Drag and Drop a PDF here\n\nAn XML map will be saved\nin the same folder as the PDF.", 
        bg="#f4f4f4", 
        font=("Helvetica", 12),
        justify="center"
    )
    lbl.pack(expand=True, fill=tk.BOTH, padx=20, pady=20)

    # Register the window as a file drop target
    root.drop_target_register(DND_FILES)
    root.dnd_bind('<<Drop>>', drop)

    root.mainloop()

if __name__ == '__main__':
    main()
