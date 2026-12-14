from img2table.document import PDF
from img2table.ocr import TesseractOCR
import os

def extract_scanned_tables(pdf_path, excel_path):
    print(f"Scanning '{pdf_path}' with OCR...")

    # --- IMPORTANT: TESSERACT PATH ---
    # Windows users: You must point this to where you installed Tesseract.
    # Mac/Linux users: You can usually change this to just tesseract_cmd="tesseract"
    tesseract_exe = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
    
    if not os.path.exists(tesseract_exe):
        print(f"Error: Tesseract not found at {tesseract_exe}")
        print("Please install Tesseract or update the path in the script.")
        return

    try:
        # Initialize the OCR engine
        ocr = TesseractOCR(n_threads=1, lang="eng", tesseract_cmd=tesseract_exe)

        # Load the scanned PDF
        pdf_document = PDF(src=pdf_path)

        # Process and export directly to Excel
        # borderless_tables=True helps if the table lacks rigid gridlines
        pdf_document.to_xlsx(
            dest=excel_path,
            ocr=ocr,
            implicit_rows=False,
            borderless_tables=True,
            min_confidence=50
        )
        
        print(f"Success! OCR extraction saved to: {excel_path}")
        
    except Exception as e:
        print(f"An error occurred during OCR: {e}")

if __name__ == "__main__":
    # Define your input and output files
    input_pdf = "scanned_document.pdf"
    output_excel = "ocr_extracted_tables.xlsx"
    
    extract_scanned_tables(input_pdf, output_excel)