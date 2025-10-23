#!/usr/bin/env python3
"""
Quick format comparison - Generate a single QR in different formats for testing
"""
import qrcode
import os

def generate_comparison_qrs():
    """Generate the same employee data in different QR formats for comparison"""
    
    # Sample employee data
    name = "Ramesh Kumar"
    company = "Sandha Global IT" 
    phone = "+919876543210"
    blood_group = "B+"
    address = "Sundargarh, Odisha"
    
    formats = {
        "1_Professional": f"""═══════════════════════════════
📋 EMPLOYEE INFORMATION
═══════════════════════════════

👤 Name: {name}
🏢 Company: {company}
📞 Phone: {phone}
🩸 Blood Group: {blood_group}
📍 Address: {address}

═══════════════════════════════
🔍 Scan completed successfully""",
        
        "2_Simple": f"""Name: {name}
Company: {company}
Phone: {phone}
Blood Group: {blood_group}
Address: {address}""",
        
        "3_vCard": f"""BEGIN:VCARD
VERSION:3.0
FN:{name}
ORG:{company}
TEL;TYPE=CELL:{phone}
ADR;TYPE=HOME:;;{address};;;;
NOTE:Blood Group: {blood_group}
END:VCARD"""
    }
    
    print("🔍 GENERATING COMPARISON QR CODES")
    print("=" * 50)
    
    for format_name, data in formats.items():
        try:
            qr = qrcode.QRCode(
                version=None,
                error_correction=qrcode.constants.ERROR_CORRECT_H,
                box_size=15,
                border=6,
            )
            qr.add_data(data)
            qr.make(fit=True)
            
            img = qr.make_image(fill_color="black", back_color="white")
            
            filename = f"test_{format_name}.png"
            filepath = os.path.join(os.path.dirname(__file__), filename)
            img.save(filepath)
            
            print(f"✅ {format_name}: {filename}")
            print(f"   Version: {qr.version}, Size: {img.size}")
            
        except Exception as e:
            print(f"❌ Error with {format_name}: {e}")
    
    print("\n" + "=" * 50)
    print("📱 TEST ALL THREE FORMATS:")
    print("1. Professional - Best for display (recommended)")
    print("2. Simple - Basic text format")
    print("3. vCard - For contact saving")
    print("=" * 50)

if __name__ == "__main__":
    generate_comparison_qrs()