# cap2.py

import re
import sqlite3
import fitz
import pytesseract
from PIL import Image

# --- Path to Tesseract (update if needed) ---
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

# --- Dummy database connection (for checks only, setup is in main.py) ---
DB_PATH = "dl_database.db"

# --- DL regex: 2 letters + 2 digits + optional space/hyphen + 11 digits ---
DL_REGEX = r"[A-Z]{2}\d{2}[-\s]?\d{11}"

# --- OCR preprocessing to fix common misreads ---
def clean_ocr_text(text):
    text = text.upper()
    text = text.replace("O", "0") # OCR misreads '0' as 'O'
    text = text.replace("I", "1") # OCR misreads '1' as 'I'
    text = text.replace("|", "1") # OCR misreads '1' as '|'
    text = text.replace("S", "5") # OCR misreads '5' as 'S'
    return text

# --- Extract text from PDF using OCR ---
def extract_text_ocr(pdf_path):
    text = ""
    try:
        doc = fitz.open(pdf_path) # Open PDF
        for page_num in range(len(doc)):
            pix = doc[page_num].get_pixmap()
            img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
            text += pytesseract.image_to_string(img)
        return text
    except Exception as e:
        print(f"Error extracting text from PDF: {e}")
        return None

# --- Normalize DL for DB comparison ---
def normalize_dl(dl_number):
    return re.sub(r"[-\s]", "", dl_number.upper())

# --- Check DL against DB ---
def check_dl_in_db(dl_number):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT dl_number FROM dl_records")
    rows = cursor.fetchall()
    conn.close()
    for row in rows:
        if normalize_dl(row[0]) == normalize_dl(dl_number):
            return True
    return False

# --- Main function ---
def validate_dl_from_pdf(pdf_path):
    print("Step 1: Extracting text from PDF using OCR...")
    raw_text = extract_text_ocr(pdf_path)
    
    if not raw_text:
        return "Failed to extract text from the PDF. Please check the file format."

    # Clean OCR text for better matching
    raw_text_clean = clean_ocr_text(raw_text)
    
    # Find DL numbers
    matches = re.findall(DL_REGEX, raw_text_clean)
    matches = [m.strip() for m in matches] # remove extra spaces

    if matches:
        all_results = []
        for dl in matches:
            in_db = check_dl_in_db(dl)
            if in_db:
                all_results.append(f"✅ Driving Licence with number '{dl}' is valid and found in the database.")
            else:
                all_results.append(f"❌ Driving Licence with number '{dl}' is not in the database.")
        
        return "\n".join(all_results)
    else:
        return "❌ No valid Driving Licence number found in the PDF."

# --- Entry Point ---
if __name__ == "__main__":
    # Note: This block is for standalone testing of cap2.py. 
    # It sets up the DB, which is also done in main.py.
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("CREATE TABLE IF NOT EXISTS dl_records (id INTEGER PRIMARY KEY AUTOINCREMENT, dl_number TEXT UNIQUE)")
    cursor.execute("DELETE FROM dl_records")
    cursor.execute("INSERT OR IGNORE INTO dl_records (dl_number) VALUES (?)", ("CG10 20220007048",))
    cursor.execute("INSERT OR IGNORE INTO dl_records (dl_number) VALUES (?)", ("GJ15 20230009655",))
    conn.commit()
    conn.close()

    pdf_file = input("Enter path to Driving Licence PDF: ").strip().strip('"')
    print(validate_dl_from_pdf(pdf_file))