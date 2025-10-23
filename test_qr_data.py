#!/usr/bin/env python3
"""
Test script to verify QR code contains proper data
"""
from PIL import Image
from pyzbar import pyzbar
import os

def test_qr_code(image_path):
    """Test what data is in a QR code"""
    if not os.path.exists(image_path):
        print(f"Image not found: {image_path}")
        return
        
    try:
        # Load the image
        image = Image.open(image_path)
        
        # Decode QR codes in the image
        qr_codes = pyzbar.decode(image)
        
        if qr_codes:
            for qr in qr_codes:
                data = qr.data.decode('utf-8')
                print(f"QR Code data from {os.path.basename(image_path)}:")
                print("=" * 50)
                print(data)
                print("=" * 50)
        else:
            print(f"No QR code found in {image_path}")
            
    except ImportError:
        print("pyzbar not installed. Install with: pip install pyzbar")
    except Exception as e:
        print(f"Error reading QR code: {e}")

if __name__ == "__main__":
    # Test the first QR code
    qr_path = r"C:\Users\R A J A\Pyton_proj\EMPLOYEES_QR\qrcodes\001_Ramesh_Kumar.png"
    test_qr_code(qr_path)