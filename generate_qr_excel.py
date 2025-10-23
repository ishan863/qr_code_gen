#!/usr/bin/env python3
"""
generate_qr_excel.py

Read employees.xlsx, generate QR codes for each person, optionally embed a logo,
and compile the images into a multi-page A4 PDF (Division_QR_Codes.pdf).

Usage:
    python generate_qr_excel.py

Requirements:
    pip install qrcode[pil] reportlab pandas pillow openpyxl

"""
from __future__ import annotations

import os
import sys
from typing import List, Optional

import pandas as pd
import qrcode
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.pdfgen import canvas


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
EXCEL_FILE = os.path.join(BASE_DIR, "employees.xlsx")
QRCODES_DIR = os.path.join(BASE_DIR, "qrcodes")
OUTPUT_DIR = os.path.join(BASE_DIR, "output")
OUTPUT_PDF = os.path.join(OUTPUT_DIR, "Division_QR_Codes.pdf")
LOGO_FILE = os.path.join(BASE_DIR, "logo.png")  # optional


REQUIRED_COLUMNS = ["Company", "Name", "Designation", "Phone", "BloodGroup", "Address"]


def ensure_dirs():
    os.makedirs(QRCODES_DIR, exist_ok=True)
    os.makedirs(OUTPUT_DIR, exist_ok=True)


def load_data(excel_path: str) -> pd.DataFrame:
    if not os.path.exists(excel_path):
        print(f"Error: Excel file not found at {excel_path}")
        sys.exit(1)

    try:
        df = pd.read_excel(excel_path, engine="openpyxl")
    except Exception as e:
        print(f"Error reading Excel file: {e}")
        sys.exit(1)

    # normalize column names
    df_columns = list(df.columns)
    missing = [c for c in REQUIRED_COLUMNS if c not in df_columns]
    if missing:
        print(f"Error: Excel file is missing required columns: {missing}")
        sys.exit(1)

    # drop rows where Name is NaN or empty
    df = df.dropna(subset=["Name"])  # skip empty rows
    df = df.fillna("")
    return df


def build_payload(row: pd.Series, format_type: str = "professional") -> str:
    # Clean and format the data properly
    company = str(row.get('Company', '')).strip()
    name = str(row.get('Name', '')).strip()
    designation = str(row.get('Designation', '')).strip()
    phone = str(row.get('Phone', '')).strip()
    blood_group = str(row.get('BloodGroup', '')).strip()
    address = str(row.get('Address', '')).strip()
    
    # Ensure phone has + prefix if it doesn't already
    if phone and not phone.startswith('+'):
        phone = f"+{phone}"
    
    if format_type == "professional":
        # Professional business card format with colorful icons and clear labels
        lines = [
            f"👨‍💼 Name: {name}",
            f"🏢 Company: {company}",
            f"💼 Designation: {designation}",
            f"📱 Phone: {phone}",
            f"🩸 Blood Group: {blood_group}",
            f"🌍 Address: {address}"
        ]
        return "\n".join(lines)
    
    elif format_type == "vcard":
        # vCard format - for contact saving (if needed)
        vcard_lines = [
            "BEGIN:VCARD",
            "VERSION:3.0",
            f"FN:{name}",
            f"ORG:{company}",
            f"TITLE:{designation}",
            f"TEL;TYPE=CELL:{phone}",
            f"ADR;TYPE=HOME:;;{address};;;;",
            f"NOTE:Blood Group: {blood_group}",
            "END:VCARD"
        ]
        return "\n".join(vcard_lines)
    
    else:
        # Simple text format
        parts = [
            f"Name: {name}",
            f"Company: {company}",
            f"Designation: {designation}",
            f"Phone: {phone}",
            f"Blood Group: {blood_group}",
            f"Address: {address}",
        ]
        # Filter out empty parts
        parts = [part for part in parts if not part.endswith(': ')]
        return "\n".join(parts)


def generate_qr_image(payload: str, dest_path: str, logo_path: Optional[str] = None, box_size: int = 15) -> None:
    if not payload.strip():
        print(f"Warning: Empty payload for {dest_path}")
        return
        
    # Create QR with high error correction to allow logo overlay and ensure scannability
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_H,  # Highest error correction
        box_size=box_size,  # Larger box size for better scanning
        border=6,  # More border for better recognition
    )
    
    # Ensure payload is properly encoded
    qr.add_data(payload)
    qr.make(fit=True)

    img = qr.make_image(fill_color="black", back_color="white").convert("RGB")

    if logo_path and os.path.exists(logo_path):
        try:
            logo = Image.open(logo_path).convert("RGBA")
            # calculate logo size: smaller logo (15% of QR width) for better scanning
            qr_w, qr_h = img.size
            factor = 7  # Smaller logo to preserve scannability
            logo_size = (qr_w // factor, qr_h // factor)
            logo.thumbnail(logo_size, Image.LANCZOS)

            # center logo
            lx = (qr_w - logo.width) // 2
            ly = (qr_h - logo.height) // 2
            img.paste(logo, (lx, ly), logo)
        except Exception as e:
            print(f"Warning: failed to add logo: {e}")

    img.save(dest_path)


def generate_all_qrs(df: pd.DataFrame, logo_path: Optional[str] = None, format_type: str = "professional") -> List[str]:
    paths = []
    for idx, row in df.iterrows():
        name = str(row.get("Name", "")).strip()
        if not name:
            continue
        safe_name = "_".join(name.split())
        filename = f"{idx+1:03d}_{safe_name}.png"
        dest = os.path.join(QRCODES_DIR, filename)
        payload = build_payload(row, format_type=format_type)
        generate_qr_image(payload, dest, logo_path=logo_path, box_size=15)  # Larger box size
        paths.append(dest)
    return paths


def cm_to_points(cm_value: float) -> float:
    # reportlab uses points (1 pt = 1/72 inch); 1 cm = 28.3464567 points
    return cm_value * cm  # reportlab.lib.units.cm already maps to points


def compile_pdf(image_paths: List[str], output_pdf: str, per_row: int = 4, per_col: int = 4, qr_cm: float = 6.5):
    # A4 size
    page_w, page_h = A4
    c = canvas.Canvas(output_pdf, pagesize=A4)

    margin = cm_to_points(1.5)  # 1.5 cm margins
    usable_w = page_w - 2 * margin
    usable_h = page_h - 2 * margin

    qr_w = cm_to_points(qr_cm)
    qr_h = qr_w
    text_space = cm_to_points(1.5)  # More space for name text below QR

    # Calculate cell dimensions including spacing
    cell_w = usable_w / per_row
    cell_h = usable_h / per_col
    
    # Center QR within each cell
    qr_offset_x = (cell_w - qr_w) / 2
    qr_offset_y = (cell_h - qr_h - text_space) / 2

    font_name = "Helvetica-Bold"
    font_size = 12  # Larger font for better readability
    c.setFont(font_name, font_size)

    col = 0
    row = 0
    for i, img_path in enumerate(image_paths):
        if col >= per_row:
            col = 0
            row += 1

        if row >= per_col:
            c.showPage()
            c.setFont(font_name, font_size)
            col = 0
            row = 0

        # Calculate position within grid
        x = margin + col * cell_w + qr_offset_x
        y = page_h - margin - (row + 1) * cell_h + qr_offset_y

        # Draw cell border for better organization
        cell_x = margin + col * cell_w
        cell_y = page_h - margin - (row + 1) * cell_h
        c.setStrokeColorRGB(0.9, 0.9, 0.9)  # Very light gray border
        c.setLineWidth(0.5)
        c.rect(cell_x, cell_y, cell_w, cell_h, stroke=1, fill=0)

        # draw image centered in the cell
        try:
            c.drawImage(img_path, x, y, width=qr_w, height=qr_h, preserveAspectRatio=True, mask='auto')
        except Exception as e:
            print(f"Warning: could not draw image {img_path}: {e}")

        # draw name below with better formatting
        # derive name from filename: remove index and extension
        base = os.path.basename(img_path)
        name_part = os.path.splitext(base)[0]
        # remove leading digits and underscore
        if '_' in name_part:
            display_name = name_part.split('_', 1)[1].replace('_', ' ')
        else:
            display_name = name_part

        text_x = cell_x + cell_w / 2  # Center in cell
        text_y = y - cm_to_points(1.0)  # Below QR code
        c.setFillColorRGB(0.1, 0.1, 0.1)  # Dark text
        c.setFont(font_name, font_size)
        c.drawCentredString(text_x, text_y, display_name)

        col += 1

    c.save()


def main():
    ensure_dirs()
    df = load_data(EXCEL_FILE)
    logo = LOGO_FILE if os.path.exists(LOGO_FILE) else None
    if logo:
        print(f"Using logo: {logo}")
    else:
        print("No logo found; proceeding without logo.")

    print(f"Found {len(df)} rows. Generating QR codes in professional text format (all scanners compatible)...")
    image_paths = generate_all_qrs(df, logo_path=logo, format_type="professional")
    if not image_paths:
        print("No QR codes generated. Exiting.")
        sys.exit(1)

    print(f"Generated {len(image_paths)} QR images into {QRCODES_DIR}")
    print("Compiling PDF...")
    # pick layout: 3x3 grid for 9 larger QR codes per page - better scanning
    compile_pdf(image_paths, OUTPUT_PDF, per_row=3, per_col=3, qr_cm=6.0)
    print(f"PDF saved to {OUTPUT_PDF}")


if __name__ == "__main__":
    main()
