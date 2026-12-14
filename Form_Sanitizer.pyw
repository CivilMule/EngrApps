import sys
import os
import docx
from docx.oxml import OxmlElement
from docx.oxml.ns import qn, nsmap
import fitz  # PyMuPDF

from PyQt5.QtWidgets import QApplication, QMainWindow, QLabel, QVBoxLayout, QWidget, QMessageBox
from PyQt5.QtCore import Qt


def process_word_document(file_path: str):
    """Unchecks checkboxes and clears form fields/combo boxes in the given Word document."""
    doc = docx.Document(file_path)
    
    counts = {
        "sdt_checkbox": 0,
        "legacy_checkbox": 0,
        "sdt_text_combo": 0,
        "legacy_text": 0,
        "legacy_combo": 0
    }

    # 1. Uncheck Modern Content Control Checkboxes
    sdt_checkboxes = doc.element.xpath('.//w14:checkbox')
    for cb in sdt_checkboxes:
        checked_elems = cb.xpath('./w14:checked', namespaces=nsmap)
        if checked_elems:
            checked_elems[0].set(qn('w14:val'), '0')
        else:
            checked_elem = OxmlElement('w14:checked')
            checked_elem.set(qn('w14:val'), '0')
            cb.append(checked_elem)
        counts["sdt_checkbox"] += 1

    # 2. Uncheck Legacy Form Field Checkboxes
    legacy_checkboxes = doc.element.xpath('.//w:checkBox')
    for cb in legacy_checkboxes:
        checked_elems = cb.xpath('./w:checked', namespaces=nsmap)
        if checked_elems:
            checked_elems[0].set(qn('w:val'), '0')
        else:
            checked_elem = OxmlElement('w:checked')
            checked_elem.set(qn('w:val'), '0')
            cb.append(checked_elem)
        counts["legacy_checkbox"] += 1

    # 3. Clear Modern Content Controls (Text Fields & Combo Boxes)
    sdt_elements = doc.element.xpath('.//w:sdt')
    for sdt in sdt_elements:
        sdtPr = sdt.find(qn('w:sdtPr'))
        if sdtPr is not None:
            if not sdtPr.xpath('.//w14:checkbox'):
                content = sdt.find(qn('w:sdtContent'))
                if content is not None:
                    for t in content.xpath('.//w:t'):
                        t.text = ''
                    counts["sdt_text_combo"] += 1

    # 4. Clear Legacy Text Fields
    legacy_texts = doc.element.xpath('.//w:textInput')
    for text_input in legacy_texts:
        default_elem = text_input.find(qn('w:default'))
        if default_elem is not None:
            default_elem.set(qn('w:val'), '')
        counts["legacy_text"] += 1

    # 5. Clear Legacy Combo Boxes (Dropdowns)
    legacy_dropdowns = doc.element.xpath('.//w:dropDown')
    for drop_down in legacy_dropdowns:
        result_elem = drop_down.find(qn('w:result'))
        if result_elem is not None:
            result_elem.set(qn('w:val'), '0')
        counts["legacy_combo"] += 1

    folder, filename = os.path.split(file_path)
    name, ext = os.path.splitext(filename)
    output_path = os.path.join(folder, f"{name}_cleared{ext}")

    doc.save(output_path)
    return output_path, counts


def process_pdf_document(file_path: str):
    """
    Forcefully clears standard AcroForm fields (main intent) 
    and injects a JavaScript reset fallback for XFA documents (edge case).
    """
    doc = fitz.open(file_path)
    cleared_count = 0
    
    # MAIN INTENT: Clear Standard AcroForm Widgets
    for page in doc:
        for widget in page.widgets():
            # Standard API wipe
            if widget.field_type in [fitz.PDF_WIDGET_TYPE_CHECKBOX, fitz.PDF_WIDGET_TYPE_RADIOBUTTON]:
                widget.field_value = "Off"
            else:
                widget.field_value = ""
            widget.update()
            
            # Force wipe underlying dictionaries directly
            xref = widget.xref
            doc.xref_set_key(xref, "V", "()")
            doc.xref_set_key(xref, "AS", "null")
            doc.xref_set_key(xref, "AP", "null")
            cleared_count += 1

    # EDGE CASE: Inject Document-Level JavaScript for Dynamic XFA Forms
    # We bypass PyMuPDF's lack of a JS helper by writing the Action dictionary 
    # directly into the PDF Catalog's OpenAction key using ASCII hex.
    try:
        # The Javascript code that Adobe will run on open
        js_code = "try{this.resetForm();}catch(e){}; try{xfa.host.resetData();}catch(e){};"
        
        # Hex encode to safely bypass any PDF parenthesis/bracket escaping issues
        js_hex = js_code.encode("ascii").hex()
        
        # Locate the Root Catalog XREF
        trailer = doc.pdf_trailer()
        root_str = doc.xref_get_key(trailer, "Root")[1]
        catalog_xref = int(root_str.split()[0])
        
        # Inject the OpenAction Dictionary inline
        action_dict = f"<< /Type /Action /S /JavaScript /JS <{js_hex}> >>"
        doc.xref_set_key(catalog_xref, "OpenAction", action_dict)
    except Exception as e:
        print(f"Failed to inject JavaScript: {e}")
            
    folder, filename = os.path.split(file_path)
    name, ext = os.path.splitext(filename)
    output_path = os.path.join(folder, f"{name}_cleared{ext}")
    
    # Save with garbage collection to ensure cleaned streams are committed
    doc.save(output_path, garbage=3, deflate=True)
    doc.close()
    
    return output_path, cleared_count


class DropZoneApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Document Form Cleaner (Word & PDF)")
        self.setGeometry(300, 300, 480, 260)
        self.setAcceptDrops(True)

        self.default_style = """
            QLabel {
                border: 2px dashed #aaa;
                border-radius: 12px;
                font-size: 16px;
                color: #555;
                background-color: #fafafa;
            }
        """
        self.hover_style = """
            QLabel {
                border: 2px dashed #007bff;
                border-radius: 12px;
                font-size: 16px;
                color: #007bff;
                background-color: #eef5ff;
            }
        """

        self.label = QLabel("Drag & Drop your .docx or .pdf file here", self)
        self.label.setAlignment(Qt.AlignCenter)
        self.label.setStyleSheet(self.default_style)

        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.addWidget(self.label)

        container = QWidget()
        container.setLayout(layout)
        self.setCentralWidget(container)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            self.label.setStyleSheet(self.hover_style)

    def dragLeaveEvent(self, event):
        self.label.setStyleSheet(self.default_style)

    def dropEvent(self, event):
        self.label.setStyleSheet(self.default_style)
        
        for url in event.mimeData().urls():
            file_path = url.toLocalFile()
            ext = file_path.lower()

            try:
                if ext.endswith('.docx'):
                    out_path, counts = process_word_document(file_path)
                    total_cleared = sum(counts.values())
                    
                    QMessageBox.information(
                        self,
                        "Success!",
                        f"Word file processed successfully!\n\n"
                        f"Total Elements Cleared: {total_cleared}\n"
                        f"Saved as:\n{out_path}"
                    )
                    
                elif ext.endswith('.pdf'):
                    out_path, cleared_count = process_pdf_document(file_path)
                    
                    QMessageBox.information(
                        self,
                        "Success!",
                        f"PDF file processed successfully!\n\n"
                        f"Total PDF Widgets Cleared: {cleared_count}\n"
                        f"(XFA dynamic reset injected)\n\n"
                        f"Saved as:\n{out_path}"
                    )
                else:
                    QMessageBox.warning(self, "Invalid File", "Please drop a valid Word (.docx) or PDF (.pdf) document.")
            
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to process file:\n{str(e)}")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = DropZoneApp()
    window.show()
    sys.exit(app.exec_())