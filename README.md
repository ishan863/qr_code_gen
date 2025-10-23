# 📱 QR Code Generator Pro

**Professional Employee QR Code Generation System**

A comprehensive Streamlit-based application for generating professional QR codes from employee data with batch processing, search functionality, and PDF export capabilities.

## 🚀 Features

### ✨ Core Features
- **📤 Excel Upload & Processing** - Upload employee data from Excel files
- **🎨 Professional QR Generation** - Generate QR codes with company logos
- **📄 PDF Compilation** - Batch compile QR codes into professional PDFs
- **🔍 Smart Search** - Fuzzy search with auto-suggestions
- **📊 Interactive Dashboard** - Real-time statistics and generation logs
- **➕ Manual Entry** - Add individual employees manually
- **⚙️ Customizable Settings** - Configure QR formats, sizes, and layouts

### 🎯 Advanced Features
- **🔄 Batch Processing** - Generate multiple QR codes simultaneously
- **📱 Cross-Platform QR Codes** - Compatible with all QR scanners
- **🖨️ Print-Ready PDFs** - Optimized layouts for printing
- **💾 Local Database** - SQLite storage for offline functionality
- **📈 Generation Analytics** - Track QR generation history
- **🎨 Professional UI** - Clean, modern interface with tabs
- **🔧 File Management** - Organized file structure and cleanup

## 📋 Requirements

### Python Dependencies
```
streamlit==1.28.1
qrcode[pil]==7.4.2
reportlab==4.0.4
pandas==2.0.3
pillow==10.0.0
openpyxl==3.1.2
flask==2.3.3
plotly==5.15.0
pyzbar==0.1.9
```

### System Requirements
- Python 3.8 or higher
- Windows/macOS/Linux
- 500MB free disk space
- Internet connection (for initial setup)

## 🛠️ Installation

### Quick Start
1. **Clone the repository:**
   ```bash
   git clone https://github.com/ishan863/qr_code_gen.git
   cd qr_code_gen
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the application:**
   ```bash
   streamlit run app.py
   ```

### Desktop App (Windows)
1. **Double-click:** `run_app.bat`
2. **Or use:** `run_new_app.bat` for the enhanced version

## 📖 Usage Guide

### 1. Upload Employee Data
- Navigate to **"Upload & Generate"** tab
- Upload Excel file with required columns:
  - Company, Name, Designation, Phone, BloodGroup, Address
- Preview data and generate QR codes

### 2. Search & Manage
- Use **"Search QR Codes"** for smart employee search
- Fuzzy matching with auto-suggestions
- Batch operations (generate, print, export)
- Individual QR management

### 3. Dashboard Overview
- View **generation statistics**
- **Recent activity logs**
- **Batch processing history**
- **Quick actions** for common tasks

### 4. Manual Entry
- Add employees individually
- Real-time QR preview
- Custom generation options

## 📁 Project Structure

```
qr_code_gen/
├── app.py                 # Main Streamlit application
├── app_new.py            # Enhanced version (latest)
├── generate_qr_excel.py  # Core QR generation logic
├── flask_app.py          # Alternative Flask interface
├── requirements.txt      # Python dependencies
├── run_app.bat          # Windows launcher
├── employees.xlsx       # Sample employee data
├── logo.png             # Company logo for QR codes
├── qrcodes/             # Generated QR code images
├── output/              # PDF output directory
└── README.md            # This file
```

## ⚙️ Configuration

### QR Code Settings
- **Format Options:** Professional Text, vCard, Simple Text
- **Grid Layouts:** 3×3, 4×4, 5×4 per page
- **Sizes:** 4cm, 5cm, 6cm, 7cm
- **Logo Integration:** Optional company logo embedding

### Data Format
Excel file must contain these columns:
| Column | Description | Example |
|--------|-------------|---------|
| Company | Company name | "Sandha Global IT" |
| Name | Employee full name | "John Doe" |
| Designation | Job title | "Software Engineer" |
| Phone | Contact number | "+91XXXXXXXXXX" |
| BloodGroup | Blood type | "O+" |
| Address | Full address | "123 Main St, City" |

## 🎨 QR Code Formats

### Professional Text Format
```
👨‍💼 Name: John Doe
🏢 Company: Sandha Global IT
💼 Designation: Software Engineer
📱 Phone: +91XXXXXXXXXX
🩸 Blood Group: O+
🌍 Address: 123 Main St, City
```

### vCard Format
Standard contact card format compatible with all devices.

## 📊 Features Breakdown

### Dashboard
- **Real-time Statistics** - Total employees, generations, success rates
- **Generation History** - Detailed logs with timestamps
- **Quick Actions** - Fast access to common operations
- **Visual Analytics** - Charts and graphs for insights

### Search System
- **Fuzzy Matching** - Find employees with partial names
- **Auto-Suggestions** - Google-like search experience
- **Advanced Filters** - Company, designation, QR status
- **Batch Operations** - Bulk actions on search results

### QR Generation
- **High Error Correction** - Reliable scanning even with damage
- **Logo Integration** - Professional branding
- **Multiple Formats** - Text, vCard, custom formats
- **Batch Processing** - Generate hundreds of QR codes

### PDF Export
- **Professional Layouts** - Clean, print-ready designs
- **Multiple Grid Options** - 3×3, 4×4, 5×4 layouts
- **Name Labels** - Employee names under each QR code
- **Batch Compilation** - Combine multiple employees

## 🔧 Troubleshooting

### Common Issues

**1. Import Errors**
```bash
pip install --upgrade streamlit pandas qrcode[pil] reportlab
```

**2. Excel File Not Recognized**
- Ensure file has .xlsx extension
- Check column names match exactly
- Remove empty rows

**3. QR Codes Not Generating**
- Check file permissions in qrcodes/ directory
- Ensure logo.png exists (optional)
- Verify employee data is complete

**4. PDF Export Issues**
- Check output/ directory permissions
- Ensure reportlab is properly installed
- Clear temporary files

## 🛡️ Security & Privacy

- **Local Processing** - All data processed locally
- **No Cloud Storage** - Employee data stays on your machine
- **SQLite Database** - Secure local storage
- **File Encryption** - Optional data encryption support

## 🚀 Performance Optimization

- **Concurrent Processing** - Multi-threaded QR generation
- **Memory Management** - Efficient handling of large datasets
- **Caching** - Smart caching for repeated operations
- **Progress Tracking** - Real-time progress indicators

## 📱 Export as Desktop App

### Using PyInstaller
```bash
pip install pyinstaller
pyinstaller --onedir --windowed --add-data "logo.png;." app.py
```

### Using Auto-py-to-exe
```bash
pip install auto-py-to-exe
auto-py-to-exe
```

## 🤝 Contributing

1. Fork the repository
2. Create feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit changes (`git commit -m 'Add AmazingFeature'`)
4. Push to branch (`git push origin feature/AmazingFeature`)
5. Open Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 👨‍💻 Author

**Ishan863**
- GitHub: [@ishan863](https://github.com/ishan863)
- Repository: [qr_code_gen](https://github.com/ishan863/qr_code_gen)

## 🙏 Acknowledgments

- Streamlit team for the amazing framework
- QRCode library contributors
- ReportLab for PDF generation
- Community feedback and suggestions

## 📞 Support

For support and questions:
- Open an [Issue](https://github.com/ishan863/qr_code_gen/issues)
- Check the [Wiki](https://github.com/ishan863/qr_code_gen/wiki)
- Join our [Discussions](https://github.com/ishan863/qr_code_gen/discussions)

---

**⭐ Star this repository if you find it helpful!**

Built with ❤️ using Python & Streamlit
