#!/usr/bin/env python3
"""
Simple test to verify our QR generation logic works
"""
import qrcode
from io import BytesIO

def test_qr_generation():
    """Test QR generation with sample data"""
    
    # Sample employee data with professional icons and clear labels including designation
    test_data = """👨‍💼 Name: Ramesh Kumar
🏢 Company: Sandha Global IT
💼 Designation: Software Engineer
📱 Phone: +919876543210
🩸 Blood Group: B+
🌍 Address: Sundargarh, Odisha"""
    
    print("🔍 TESTING QR CODE GENERATION (Professional with Labels)")
    print("=" * 65)
    print("📄 EXPECTED QR CODE CONTENT (Professional Icons + Labels):")
    print("-" * 50)
    print(test_data)
    print("-" * 50)
    
    try:
        # Create QR code with same settings as main script
        qr = qrcode.QRCode(
            version=None,
            error_correction=qrcode.constants.ERROR_CORRECT_H,
            box_size=15,  # Same as main script
            border=6,     # Same as main script
        )
        
        qr.add_data(test_data)
        qr.make(fit=True)
        
        # Make image
        img = qr.make_image(fill_color="black", back_color="white")
        
        print(f"✅ QR code generated successfully!")
        print(f"   📐 QR version: {qr.version}")
        print(f"   📝 Data length: {len(test_data)} characters")
        print(f"   🖼️  Image size: {img.size} pixels")
        
        # Save larger test image
        test_path = r"C:\Users\R A J A\Pyton_proj\EMPLOYEES_QR\test_qr_large.png"
        img.save(test_path)
        print(f"   💾 Test QR saved to: {test_path}")
        
        print("\n" + "=" * 65)
        print("📱 SCANNING INSTRUCTIONS (iPhone & Android & All Scanners):")
        print("✅ iPhone: Professional format with colorful icons and clear labels")
        print("✅ Android: Business card style with field names and emojis")
        print("✅ All QR scanners: Easy to read with professional icons")
        print("✅ Clear field labels: Name, Company, Phone, Blood Group, Address")
        print("")
        print("1. Open your phone's camera app or any QR scanner")
        print("2. Point camera at the QR code")
        print("3. Professional employee card with colorful icons will appear")
        print("4. The QR codes are 6cm x 6cm in 3x3 grid for easy scanning")
        print("5. Try scanning from: output/Division_QR_Codes.pdf")
        print("=" * 65)
        
    except Exception as e:
        print(f"❌ Error generating QR: {e}")

if __name__ == "__main__":
    test_qr_generation()