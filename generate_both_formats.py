#!/usr/bin/env python3
"""
Generate QR codes with different formats for testing compatibility
"""
import os
import sys
from pathlib import Path

# Add the current directory to path so we can import our modules
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from generate_qr_excel import load_data, generate_all_qrs, compile_pdf, ensure_dirs, EXCEL_FILE, OUTPUT_DIR, LOGO_FILE

def generate_multiple_formats():
    """Generate QR codes in both vCard and plain text formats"""
    ensure_dirs()
    
    # Load data
    df = load_data(EXCEL_FILE)
    logo = LOGO_FILE if os.path.exists(LOGO_FILE) else None
    
    print(f"Found {len(df)} rows. Generating QR codes in multiple formats...")
    
    # Generate vCard format (iPhone/Android compatible)
    print("\n1. Generating vCard format (iPhone/Android compatible)...")
    vcard_paths = generate_all_qrs(df, logo_path=logo, format_type="vcard")
    if vcard_paths:
        vcard_pdf = os.path.join(OUTPUT_DIR, "Division_QR_Codes_vCard.pdf")
        compile_pdf(vcard_paths, vcard_pdf, per_row=3, per_col=3, qr_cm=6.0)
        print(f"✅ vCard PDF saved: {vcard_pdf}")
    
    # Generate plain text format (readable by all scanners)
    print("\n2. Generating plain text format (readable by all scanners)...")
    # Clear qrcodes directory first
    qrcodes_dir = Path(__file__).parent / "qrcodes"
    for file in qrcodes_dir.glob("*.png"):
        file.unlink()
    
    text_paths = generate_all_qrs(df, logo_path=logo, format_type="text")
    if text_paths:
        text_pdf = os.path.join(OUTPUT_DIR, "Division_QR_Codes_Text.pdf")
        compile_pdf(text_paths, text_pdf, per_row=3, per_col=3, qr_cm=6.0)
        print(f"✅ Text PDF saved: {text_pdf}")
    
    print("\n" + "="*60)
    print("📱 TESTING INSTRUCTIONS:")
    print("1. Try scanning from Division_QR_Codes_vCard.pdf first")
    print("   - iPhone: Should show 'Add Contact' option")
    print("   - Android: Should show contact info")
    print("")
    print("2. If vCard doesn't work, try Division_QR_Codes_Text.pdf")
    print("   - Shows raw employee data in any QR scanner")
    print("="*60)

if __name__ == "__main__":
    generate_multiple_formats()