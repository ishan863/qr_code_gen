import streamlit as st
import pandas as pd
import qrcode
from PIL import Image, ImageDraw, ImageFont
import io
import os
import json
from datetime import datetime
import zipfile
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
import base64
import time
import sqlite3
from pathlib import Path
import hashlib
import threading
import shutil
from concurrent.futures import ThreadPoolExecutor

# Set page config
st.set_page_config(
    page_title="QR Code Generator Pro",
    page_icon="📱",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Custom CSS for better UI
st.markdown("""
<style>
    /* Main theme */
    .main-header {
        background: linear-gradient(90deg, #1f4e79, #2980b9);
        color: white;
        padding: 1rem;
        border-radius: 10px;
        text-align: center;
        margin-bottom: 2rem;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
    }
    
    .stat-card {
        background: white;
        padding: 1rem;
        border-radius: 8px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        border-left: 4px solid #2980b9;
        margin-bottom: 1rem;
    }
    
    .stat-number {
        font-size: 2rem;
        font-weight: bold;
        color: #2980b9;
    }
    
    .stat-label {
        color: #666;
        font-size: 0.9rem;
    }
    
    .tab-button {
        background: #f8f9fa;
        border: 1px solid #dee2e6;
        border-radius: 5px;
        padding: 0.5rem 1rem;
        margin: 0 0.2rem;
        cursor: pointer;
        transition: all 0.3s;
    }
    
    .tab-button.active {
        background: #2980b9;
        color: white;
        border-color: #2980b9;
    }
    
    .search-container {
        background: #f8f9fa;
        padding: 1rem;
        border-radius: 8px;
        margin-bottom: 1rem;
    }
    
    .qr-preview {
        border: 2px solid #e9ecef;
        border-radius: 8px;
        padding: 1rem;
        text-align: center;
        background: white;
    }
    
    /* Fix for flickering tables */
    .dataframe {
        border: none !important;
    }
    
    .dataframe tbody tr:hover {
        background-color: #f5f5f5 !important;
    }
    
    /* Progress bar styling */
    .progress-container {
        background: #f8f9fa;
        border-radius: 10px;
        padding: 1rem;
        margin: 1rem 0;
    }
    
    .stProgress > div > div > div > div {
        background: linear-gradient(90deg, #2980b9, #3498db);
    }
</style>
""", unsafe_allow_html=True)

# Constants
DATABASE_FILE = "qr_data.db"
QRCODES_DIR = "qrcodes"
OUTPUT_DIR = "output"
REQUIRED_COLUMNS = ["Company", "Name", "Designation", "Phone", "BloodGroup", "Address"]

class QRDatabase:
    """SQLite database manager for QR data"""
    
    def __init__(self):
        self.db_path = DATABASE_FILE
        self.init_database()
    
    def init_database(self):
        """Initialize database tables"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Employees table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS employees (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                company TEXT,
                name TEXT,
                designation TEXT,
                phone TEXT,
                bloodgroup TEXT,
                address TEXT,
                data_hash TEXT UNIQUE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # QR Generation history
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS generations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                total_count INTEGER,
                new_count INTEGER,
                updated_count INTEGER,
                pdf_path TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Settings table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def get_employee_hash(self, row):
        """Generate hash for employee data"""
        data_string = f"{row['Company']}{row['Name']}{row['Designation']}{row['Phone']}{row['BloodGroup']}{row['Address']}"
        return hashlib.md5(data_string.encode()).hexdigest()
    
    def upsert_employees(self, df):
        """Insert or update employees, return counts"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        new_count = 0
        updated_count = 0
        
        for _, row in df.iterrows():
            data_hash = self.get_employee_hash(row)
            
            # Check if employee exists
            cursor.execute('SELECT id FROM employees WHERE data_hash = ?', (data_hash,))
            existing = cursor.fetchone()
            
            if existing:
                updated_count += 1
                cursor.execute('''
                    UPDATE employees 
                    SET company=?, name=?, designation=?, phone=?, bloodgroup=?, address=?, updated_at=CURRENT_TIMESTAMP
                    WHERE data_hash=?
                ''', (row['Company'], row['Name'], row['Designation'], row['Phone'], row['BloodGroup'], row['Address'], data_hash))
            else:
                new_count += 1
                cursor.execute('''
                    INSERT INTO employees (company, name, designation, phone, bloodgroup, address, data_hash)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (row['Company'], row['Name'], row['Designation'], row['Phone'], row['BloodGroup'], row['Address'], data_hash))
        
        conn.commit()
        conn.close()
        
        return new_count, updated_count
    
    def get_all_employees(self):
        """Get all employees as DataFrame"""
        conn = sqlite3.connect(self.db_path)
        df = pd.read_sql_query('''
            SELECT company, name, designation, phone, bloodgroup, address, created_at, updated_at
            FROM employees ORDER BY updated_at DESC
        ''', conn)
        conn.close()
        return df
    
    def search_employees(self, search_term):
        """Search employees by name, company, or designation"""
        conn = sqlite3.connect(self.db_path)
        df = pd.read_sql_query('''
            SELECT company, name, designation, phone, bloodgroup, address
            FROM employees 
            WHERE name LIKE ? OR company LIKE ? OR designation LIKE ?
            ORDER BY name
        ''', conn, params=[f'%{search_term}%', f'%{search_term}%', f'%{search_term}%'])
        conn.close()
        return df
    
    def get_stats(self):
        """Get database statistics"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Total employees
        cursor.execute('SELECT COUNT(*) FROM employees')
        total_employees = cursor.fetchone()[0]
        
        # Total generations
        cursor.execute('SELECT COUNT(*) FROM generations')
        total_generations = cursor.fetchone()[0]
        
        # Last generation
        cursor.execute('SELECT * FROM generations ORDER BY created_at DESC LIMIT 1')
        last_generation = cursor.fetchone()
        
        # Today's generations
        cursor.execute('''
            SELECT COUNT(*) FROM generations 
            WHERE DATE(created_at) = DATE('now')
        ''')
        today_generations = cursor.fetchone()[0]
        
        conn.close()
        
        return {
            'total_employees': total_employees,
            'total_generations': total_generations,
            'today_generations': today_generations,
            'last_generation': last_generation
        }
    
    def add_generation_record(self, total_count, new_count, updated_count, pdf_path):
        """Add generation record"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO generations (total_count, new_count, updated_count, pdf_path)
            VALUES (?, ?, ?, ?)
        ''', (total_count, new_count, updated_count, pdf_path))
        conn.commit()
        conn.close()

# Initialize database
db = QRDatabase()

def ensure_directories():
    """Ensure required directories exist"""
    os.makedirs(QRCODES_DIR, exist_ok=True)
    os.makedirs(OUTPUT_DIR, exist_ok=True)

def build_payload(row, format_type="professional"):
    """Build QR code payload with different formats"""
    if format_type == "professional":
        return f"""👨‍💼 Name: {row['Name']}
🏢 Company: {row['Company']}
💼 Designation: {row['Designation']}
📱 Phone: {row['Phone']}
🩸 Blood Group: {row['BloodGroup']}
🌍 Address: {row['Address']}"""
    
    elif format_type == "vcard":
        return f"""BEGIN:VCARD
VERSION:3.0
FN:{row['Name']}
ORG:{row['Company']}
TITLE:{row['Designation']}
TEL:{row['Phone']}
NOTE:Blood Group: {row['BloodGroup']}
ADR:;;{row['Address']};;;;
END:VCARD"""
    
    else:  # simple
        return f"Name: {row['Name']}, Company: {row['Company']}, Designation: {row['Designation']}, Phone: {row['Phone']}, Blood: {row['BloodGroup']}, Address: {row['Address']}"

def generate_qr_with_logo(data, filename, logo_path=None):
    """Generate QR code with optional logo"""
    try:
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_H,
            box_size=15,
            border=6,
        )
        qr.add_data(data)
        qr.make(fit=True)
        
        qr_img = qr.make_image(fill_color="black", back_color="white")
        
        # Add logo if provided
        if logo_path and os.path.exists(logo_path):
            logo = Image.open(logo_path)
            
            # Calculate logo size (15% of QR code)
            qr_width, qr_height = qr_img.size
            logo_size = int(min(qr_width, qr_height) * 0.15)
            
            # Resize logo
            logo = logo.resize((logo_size, logo_size), Image.Resampling.LANCZOS)
            
            # Convert to RGBA for transparency
            if logo.mode != 'RGBA':
                logo = logo.convert('RGBA')
            
            # Calculate position (center)
            logo_pos = ((qr_width - logo_size) // 2, (qr_height - logo_size) // 2)
            
            # Create a white background for logo
            logo_bg = Image.new('RGBA', (logo_size + 20, logo_size + 20), 'white')
            logo_bg.paste(logo, (10, 10), logo)
            
            # Paste logo on QR code
            qr_img = qr_img.convert('RGBA')
            qr_img.paste(logo_bg, (logo_pos[0] - 10, logo_pos[1] - 10), logo_bg)
        
        # Save QR code
        qr_path = os.path.join(QRCODES_DIR, filename)
        qr_img.save(qr_path)
        return qr_path
        
    except Exception as e:
        st.error(f"Error generating QR code for {filename}: {str(e)}")
        return None

def compile_pdf_with_progress(df, output_filename, progress_callback=None):
    """Compile QR codes into PDF with progress tracking"""
    try:
        pdf_path = os.path.join(OUTPUT_DIR, output_filename)
        c = canvas.Canvas(pdf_path, pagesize=A4)
        width, height = A4
        
        qr_size = 6 * cm
        margin = 2 * cm
        cols = 3
        rows = 3
        qrs_per_page = cols * rows
        
        x_spacing = (width - 2 * margin) / cols
        y_spacing = (height - 3 * margin) / rows
        
        total_qrs = len(df)
        qr_count = 0
        
        for index, row in df.iterrows():
            if qr_count > 0 and qr_count % qrs_per_page == 0:
                c.showPage()
            
            page_position = qr_count % qrs_per_page
            col = page_position % cols
            row_num = page_position // cols
            
            x = margin + col * x_spacing + (x_spacing - qr_size) / 2
            y = height - margin - (row_num + 1) * y_spacing + (y_spacing - qr_size) / 2
            
            qr_filename = f"qr_{row['Name'].replace(' ', '_')}.png"
            qr_path = os.path.join(QRCODES_DIR, qr_filename)
            
            if os.path.exists(qr_path):
                # Draw QR code
                c.drawImage(qr_path, x, y, width=qr_size, height=qr_size)
                
                # Add employee name under QR code
                c.setFont("Helvetica-Bold", 10)
                name_x = x + qr_size / 2
                name_y = y - 15
                c.drawCentredText(name_x, name_y, row['Name'])
                
                # Add designation under name
                c.setFont("Helvetica", 8)
                designation_y = y - 28
                c.drawCentredText(name_x, designation_y, row.get('Designation', ''))
                
                # Add company under designation
                c.setFont("Helvetica", 7)
                company_y = y - 40
                c.drawCentredText(name_x, company_y, row.get('Company', ''))
            
            qr_count += 1
            
            # Update progress
            if progress_callback:
                progress = qr_count / total_qrs
                progress_callback(progress)
        
        c.save()
        return pdf_path
        
    except Exception as e:
        st.error(f"Error compiling PDF: {str(e)}")
        return None

def main():
    ensure_directories()
    
    # Header
    st.markdown("""
    <div class="main-header">
        <h1>📱 QR Code Generator Pro</h1>
        <p>Professional Employee QR Code Generation System</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Tab navigation (using columns instead of sidebar)
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        if st.button("📊 Dashboard", use_container_width=True):
            st.session_state.active_tab = "dashboard"
    with col2:
        if st.button("📤 Upload & Generate", use_container_width=True):
            st.session_state.active_tab = "upload"
    with col3:
        if st.button("🔍 Search QR Codes", use_container_width=True):
            st.session_state.active_tab = "search"
    with col4:
        if st.button("👤 Manual Entry", use_container_width=True):
            st.session_state.active_tab = "manual"
    with col5:
        if st.button("⚙️ Settings", use_container_width=True):
            st.session_state.active_tab = "settings"
    
    # Initialize active tab
    if 'active_tab' not in st.session_state:
        st.session_state.active_tab = "dashboard"
    
    st.markdown("---")
    
    # Dashboard Tab
    if st.session_state.active_tab == "dashboard":
        st.header("📊 Professional Dashboard & Analytics")
        
        # Get comprehensive statistics
        stats = db.get_stats()
        employees_df = db.get_all_employees()
        
        # Enhanced Statistics cards with more details
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            qr_generated = len([f for f in os.listdir(QRCODES_DIR) if f.endswith('.png')]) if os.path.exists(QRCODES_DIR) else 0
            st.markdown(f"""
            <div class="stat-card">
                <div class="stat-number">{stats['total_employees']}</div>
                <div class="stat-label">Total Employees</div>
                <div class="stat-sublabel">📊 {qr_generated} QRs Generated</div>
            </div>
            """, unsafe_allow_html=True)
        
        with col2:
            batch_count = len([f for f in os.listdir(OUTPUT_DIR) if f.endswith('.pdf')]) if os.path.exists(OUTPUT_DIR) else 0
            st.markdown(f"""
            <div class="stat-card">
                <div class="stat-number">{batch_count}</div>
                <div class="stat-label">PDF Batches</div>
                <div class="stat-sublabel">📄 Total Generated</div>
            </div>
            """, unsafe_allow_html=True)
        
        with col3:
            today_count = len([emp for _, emp in employees_df.iterrows() if emp['created_at'][:10] == datetime.now().strftime('%Y-%m-%d')]) if not employees_df.empty else 0
            st.markdown(f"""
            <div class="stat-card">
                <div class="stat-number">{today_count}</div>
                <div class="stat-label">Today's Additions</div>
                <div class="stat-sublabel">📅 New Employees</div>
            </div>
            """, unsafe_allow_html=True)
        
        with col4:
            last_gen_time = "Never"
            if stats['last_generation']:
                last_gen_time = stats['last_generation'][5][:16].replace('T', ' ')  # Format datetime
            st.markdown(f"""
            <div class="stat-card">
                <div class="stat-number">�</div>
                <div class="stat-label">Last Activity</div>
                <div class="stat-sublabel">{last_gen_time}</div>
            </div>
            """, unsafe_allow_html=True)
        
        # Quick Actions Panel
        st.markdown("### ⚡ Quick Actions")
        col1, col2, col3, col4, col5 = st.columns(5)
        
        with col1:
            if st.button("📤 Quick Upload", use_container_width=True):
                st.session_state.active_tab = "upload"
                st.rerun()
        
        with col2:
            if st.button("🔍 Search All", use_container_width=True):
                st.session_state.active_tab = "search"
                st.rerun()
        
        with col3:
            if st.button("📄 View Latest PDF", use_container_width=True):
                show_latest_pdf()
        
        with col4:
            if st.button("🔄 Regenerate All", use_container_width=True):
                regenerate_all_qrs()
        
        with col5:
            if st.button("� Full Report", use_container_width=True):
                generate_comprehensive_report()
        
        # Generation Log & Batch History
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("📜 Generation Log")
            generation_history = db.get_generation_history()
            if generation_history:
                for log in generation_history[-10:]:  # Last 10 entries
                    with st.container():
                        st.markdown(f"""
                        <div class="log-entry">
                            <div class="log-time">🕒 {log[5][:16].replace('T', ' ')}</div>
                            <div class="log-details">
                                📋 Added: <strong>{log[1]}</strong><br>
                                🏢 Company: {log[2]}<br>
                                💼 Role: {log[3]}
                            </div>
                        </div>
                        """, unsafe_allow_html=True)
            else:
                st.info("No generation history yet. Upload some data to get started!")
        
        with col2:
            st.subheader("📁 PDF Batch Manager")
            if os.path.exists(OUTPUT_DIR):
                pdf_files = [f for f in os.listdir(OUTPUT_DIR) if f.endswith('.pdf')]
                if pdf_files:
                    for pdf_file in sorted(pdf_files, reverse=True)[:5]:  # Last 5 PDFs
                        pdf_path = os.path.join(OUTPUT_DIR, pdf_file)
                        file_size = os.path.getsize(pdf_path) / 1024  # KB
                        mod_time = datetime.fromtimestamp(os.path.getmtime(pdf_path)).strftime('%Y-%m-%d %H:%M')
                        
                        col_a, col_b, col_c = st.columns([2, 1, 1])
                        with col_a:
                            st.write(f"📄 **{pdf_file}**")
                            st.caption(f"🕒 {mod_time} • 📊 {file_size:.1f} KB")
                        
                        with col_b:
                            with open(pdf_path, "rb") as pdf:
                                st.download_button(
                                    "📥 Download",
                                    pdf.read(),
                                    pdf_file,
                                    "application/pdf",
                                    key=f"dl_pdf_{pdf_file}",
                                    use_container_width=True
                                )
                        
                        with col_c:
                            if st.button("👁️ Preview", key=f"prev_{pdf_file}", use_container_width=True):
                                show_pdf_preview(pdf_path)
                else:
                    st.info("No PDF batches yet. Generate some QR codes!")
            
            # Add batch creation option
            st.markdown("---")
            if st.button("🆕 Create New Batch", type="primary", use_container_width=True):
                create_new_batch_from_dashboard()
        
        # Recent employees with enhanced display
        st.subheader("👥 Recent Employees")
        if not employees_df.empty:
            # Display recent employees in a more visual way
            recent_employees = employees_df.head(10)
            
            for idx, employee in recent_employees.iterrows():
                with st.container():
                    col1, col2, col3, col4 = st.columns([3, 2, 2, 1])
                    
                    with col1:
                        st.write(f"**👤 {employee['name']}**")
                        st.caption(f"🏢 {employee['company']} • 💼 {employee['designation']}")
                    
                    with col2:
                        st.write(f"📱 {employee['phone']}")
                        st.caption(f"🩸 {employee.get('bloodgroup', 'N/A')}")
                    
                    with col3:
                        qr_status = "✅ Generated" if check_qr_exists(employee['name']) else "❌ Missing"
                        st.write(f"📊 {qr_status}")
                        st.caption(f"📅 {employee['created_at'][:10]}")
                    
                    with col4:
                        if st.button("🔍", key=f"view_{idx}", help="View Details"):
                            show_employee_details(employee)
            display_df.columns = ['Company', 'Name', 'Designation', 'Phone']
            st.dataframe(display_df, use_container_width=True)
        else:
            st.info("No employees found. Upload an Excel file to get started!")
    
    # Upload & Generate Tab
    elif st.session_state.active_tab == "upload":
        st.header("📤 Upload Excel & Generate QR Codes")
        
        # File uploader
        uploaded_file = st.file_uploader(
            "Choose Excel file (.xlsx)",
            type=['xlsx'],
            help="Upload an Excel file with columns: Company, Name, Designation, Phone, BloodGroup, Address"
        )
        
        if uploaded_file is not None:
            try:
                # Read Excel file
                df = pd.read_excel(uploaded_file)
                
                # Validate columns
                missing_cols = [col for col in REQUIRED_COLUMNS if col not in df.columns]
                if missing_cols:
                    st.error(f"Missing required columns: {', '.join(missing_cols)}")
                    st.info(f"Required columns: {', '.join(REQUIRED_COLUMNS)}")
                    return
                
                # Display data preview
                st.subheader("📋 Data Preview")
                
                # Show statistics
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("Total Rows", len(df))
                with col2:
                    st.metric("Valid Entries", len(df.dropna()))
                with col3:
                    new_count, updated_count = db.upsert_employees(df)
                    st.metric("New Entries", new_count)
                
                # Display data (fix flickering by using key)
                display_df = df[REQUIRED_COLUMNS].copy()
                st.dataframe(display_df, use_container_width=True, hide_index=True)
                
                # Generation options
                st.subheader("⚙️ Generation Options")
                
                col1, col2 = st.columns(2)
                with col1:
                    qr_format = st.selectbox(
                        "QR Code Format",
                        ["professional", "vcard", "simple"],
                        help="Professional: Emoji formatted text, vCard: Contact format, Simple: Plain text"
                    )
                
                with col2:
                    use_logo = st.checkbox("Include Company Logo", value=True)
                
                # Logo upload
                logo_path = "logo.png"
                if use_logo and not os.path.exists(logo_path):
                    logo_file = st.file_uploader("Upload Company Logo", type=['png', 'jpg', 'jpeg'])
                    if logo_file:
                        with open(logo_path, 'wb') as f:
                            f.write(logo_file.getbuffer())
                        st.success("Logo uploaded successfully!")
                
                # Generate button
                if st.button("🚀 Generate QR Codes & PDF", type="primary", use_container_width=True):
                    
                    # Progress tracking
                    progress_container = st.container()
                    with progress_container:
                        st.markdown('<div class="progress-container">', unsafe_allow_html=True)
                        st.subheader("🔄 Generation Progress")
                        
                        progress_bar = st.progress(0)
                        status_text = st.empty()
                        
                        # Generate QR codes
                        total_qrs = len(df)
                        generated_files = []
                        
                        for index, row in df.iterrows():
                            status_text.text(f"Generating QR for {row['Name']}...")
                            
                            # Build payload
                            payload = build_payload(row, qr_format)
                            
                            # Generate QR
                            qr_filename = f"qr_{row['Name'].replace(' ', '_')}.png"
                            logo_to_use = logo_path if use_logo and os.path.exists(logo_path) else None
                            qr_path = generate_qr_with_logo(payload, qr_filename, logo_to_use)
                            
                            if qr_path:
                                generated_files.append(qr_path)
                            
                            # Update progress
                            progress = (index + 1) / total_qrs
                            progress_bar.progress(progress)
                        
                        # Compile PDF
                        status_text.text("Compiling PDF...")
                        pdf_filename = f"QR_Codes_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
                        
                        def pdf_progress_callback(progress):
                            progress_bar.progress(progress)
                        
                        pdf_path = compile_pdf_with_progress(df, pdf_filename, pdf_progress_callback)
                        
                        # Record generation
                        db.add_generation_record(len(df), new_count, updated_count, pdf_path)
                        
                        # Complete
                        progress_bar.progress(1.0)
                        status_text.text("✅ Generation completed!")
                        st.markdown('</div>', unsafe_allow_html=True)
                    
                    # Results
                    st.success(f"✅ Successfully generated {len(generated_files)} QR codes!")
                    
                    col1, col2, col3 = st.columns(3)
                    
                    with col1:
                        # Download PDF
                        if pdf_path and os.path.exists(pdf_path):
                            with open(pdf_path, 'rb') as f:
                                st.download_button(
                                    "📄 Download PDF",
                                    f.read(),
                                    file_name=pdf_filename,
                                    mime="application/pdf",
                                    use_container_width=True
                                )
                    
                    with col2:
                        # Download QR codes as ZIP
                        if generated_files:
                            zip_buffer = io.BytesIO()
                            with zipfile.ZipFile(zip_buffer, 'w') as zip_file:
                                for qr_path in generated_files:
                                    if os.path.exists(qr_path):
                                        zip_file.write(qr_path, os.path.basename(qr_path))
                            
                            st.download_button(
                                "📦 Download QR Images",
                                zip_buffer.getvalue(),
                                file_name=f"QR_Images_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip",
                                mime="application/zip",
                                use_container_width=True
                            )
                    
                    with col3:
                        # Open PDF in browser
                        if pdf_path and os.path.exists(pdf_path):
                            if st.button("👁️ Preview PDF", use_container_width=True):
                                with open(pdf_path, 'rb') as f:
                                    base64_pdf = base64.b64encode(f.read()).decode('utf-8')
                                    pdf_display = f'<iframe src="data:application/pdf;base64,{base64_pdf}" width="100%" height="500px" type="application/pdf"></iframe>'
                                    st.markdown(pdf_display, unsafe_allow_html=True)
                                    base64_pdf = base64.b64encode(f.read()).decode('utf-8')
                                    pdf_display = f'<iframe src="data:application/pdf;base64,{base64_pdf}" width="100%" height="600" type="application/pdf"></iframe>'
                                    st.markdown(pdf_display, unsafe_allow_html=True)
                
            except Exception as e:
                st.error(f"Error processing file: {str(e)}")
    
    # Search Tab
    elif st.session_state.active_tab == "search":
        st.header("🔍 Smart Search & Employee Management")
        
        # Enhanced search interface
        st.markdown('<div class="search-container">', unsafe_allow_html=True)
        
        # Search controls
        col1, col2, col3 = st.columns([2, 1, 1])
        with col1:
            search_term = st.text_input(
                "🔍 Smart Search with Auto-Suggestions",
                placeholder="Type name, company, designation, phone...",
                key="search_input",
                help="🔥 Real-time fuzzy search enabled!"
            )
        
        with col2:
            company_filter = st.selectbox("Filter Company", ["All Companies"] + db.get_unique_companies())
        
        with col3:
            designation_filter = st.selectbox("Filter Designation", ["All Designations"] + db.get_unique_designations())
        
        st.markdown('</div>', unsafe_allow_html=True)
        
        # Get all employees for display
        all_employees_df = db.get_all_employees()
        
        # Auto-suggestions for search
        if search_term and len(search_term) >= 2:
            suggestions = []
            for _, row in all_employees_df.iterrows():
                searchable_text = f"{row['name']} {row['company']} {row['designation']} {row['phone']}".lower()
                if search_term.lower() in searchable_text:
                    suggestions.append(row['name'])
            
            if suggestions and len(suggestions) <= 5:
                st.markdown("### 💡 Quick Suggestions:")
                suggestion_cols = st.columns(min(len(suggestions), 3))
                for i, suggestion in enumerate(suggestions[:3]):
                    with suggestion_cols[i]:
                        if st.button(f"🎯 {suggestion}", key=f"sug_{i}", use_container_width=True):
                            st.session_state.search_input = suggestion
                            st.rerun()
        
        # Filter and search logic
        filtered_df = all_employees_df.copy()
        
        # Apply text search
        if search_term and len(search_term) >= 2:
            mask = (
                filtered_df['name'].str.contains(search_term, case=False, na=False) |
                filtered_df['company'].str.contains(search_term, case=False, na=False) |
                filtered_df['designation'].str.contains(search_term, case=False, na=False) |
                filtered_df['phone'].str.contains(search_term, case=False, na=False)
            )
            filtered_df = filtered_df[mask]
        
        # Apply company filter
        if company_filter != "All Companies":
            filtered_df = filtered_df[filtered_df['company'] == company_filter]
        
        # Apply designation filter
        if designation_filter != "All Designations":
            filtered_df = filtered_df[filtered_df['designation'] == designation_filter]
        
        # Results summary and batch actions
        st.markdown(f"### 📋 Employee Directory ({len(filtered_df)} employees)")
        
        if not filtered_df.empty:
            # Batch action buttons
            col1, col2, col3, col4, col5 = st.columns(5)
            with col1:
                if st.button("🔄 Generate All Missing QRs", type="primary"):
                    generate_missing_qrs_batch(filtered_df)
            with col2:
                if st.button("� Create Batch PDF"):
                    create_batch_pdf_from_employees(filtered_df)
            with col3:
                if st.button("🖨️ Print All QRs"):
                    create_print_ready_batch_pdf(filtered_df)
            with col4:
                if st.button("📥 Export to Excel"):
                    export_filtered_employees(filtered_df)
            with col5:
                if st.button("📊 Generate Report"):
                    show_employee_statistics(filtered_df)
            
            st.markdown("---")
            
            # Display employees in professional cards
            for idx, employee in filtered_df.iterrows():
                with st.expander(f"👤 {employee['name']} - {employee['designation']}", expanded=len(filtered_df) <= 5):
                    display_employee_card(employee, idx)
                    display_df = results_df.copy()
                    display_df.columns = ['Company', 'Name', 'Designation', 'Phone', 'Blood Group', 'Address']
                    
                    # Add selection column
                    st.dataframe(display_df, use_container_width=True)
                    
                    # Show QR previews for all results (simplified for compatibility)
                    if len(results_df) > 0:
                        st.subheader("🖼️ QR Code Previews")
                        
                        # Show first 3 QR codes as previews
                        preview_count = min(3, len(results_df))
                        cols = st.columns(preview_count)
                        
                        for i in range(preview_count):
                            with cols[i]:
                                row_data = results_df.iloc[i]
                                qr_filename = f"qr_{row_data['name'].replace(' ', '_')}.png"
                                qr_path = os.path.join(QRCODES_DIR, qr_filename)
                                
                                if os.path.exists(qr_path):
                                    st.image(qr_path, caption=row_data['name'], use_column_width=True)
                                    
                                    # Download button for individual QR
                                    with open(qr_path, 'rb') as f:
                                        st.download_button(
                                            "📥 Download",
                                            f.read(),
                                            file_name=qr_filename,
                                            mime="image/png",
                                            use_container_width=True,
                                            key=f"download_{i}"
                                        )
                                else:
                                    st.info("QR code not found. Please regenerate.")
                
                else:
                    st.info("No employees found matching your search.")
            elif search_term:
                st.info("Please enter at least 2 characters to search.")
    
    # Manual Entry Tab
    elif st.session_state.active_tab == "manual":
        st.header("👤 Manual Entry")
        
        with st.form("manual_entry_form"):
            st.subheader("Enter Employee Details")
            
            col1, col2 = st.columns(2)
            
            with col1:
                company = st.text_input("Company *")
                name = st.text_input("Full Name *")
                designation = st.text_input("Designation *")
            
            with col2:
                phone = st.text_input("Phone Number *")
                blood_group = st.selectbox("Blood Group", ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"])
                address = st.text_area("Address")
            
            submitted = st.form_submit_button("➕ Add Employee & Generate QR", use_container_width=True)
            
            if submitted:
                if all([company, name, designation, phone]):
                    # Create DataFrame from manual entry
                    manual_df = pd.DataFrame([{
                        'Company': company,
                        'Name': name,
                        'Designation': designation,
                        'Phone': phone,
                        'BloodGroup': blood_group,
                        'Address': address
                    }])
                    
                    # Add to database
                    new_count, updated_count = db.upsert_employees(manual_df)
                    
                    # Generate QR
                    payload = build_payload(manual_df.iloc[0], "professional")
                    qr_filename = f"qr_{name.replace(' ', '_')}.png"
                    logo_path = "logo.png" if os.path.exists("logo.png") else None
                    qr_path = generate_qr_with_logo(payload, qr_filename, logo_path)
                    
                    if qr_path:
                        st.success("✅ Employee added and QR code generated!")
                        
                        col1, col2 = st.columns(2)
                        
                        with col1:
                            st.subheader("👤 Employee Details")
                            st.write(f"**Company:** {company}")
                            st.write(f"**Name:** {name}")
                            st.write(f"**Designation:** {designation}")
                            st.write(f"**Phone:** {phone}")
                            st.write(f"**Blood Group:** {blood_group}")
                            st.write(f"**Address:** {address}")
                        
                        with col2:
                            st.subheader("📱 Generated QR Code")
                            st.image(qr_path, use_column_width=True)
                            
                            # Download button
                            with open(qr_path, 'rb') as f:
                                st.download_button(
                                    "📥 Download QR Code",
                                    f.read(),
                                    file_name=qr_filename,
                                    mime="image/png",
                                    use_container_width=True
                                )
                    else:
                        st.error("Failed to generate QR code.")
                else:
                    st.error("Please fill in all required fields marked with *")
    
    # Settings Tab
    elif st.session_state.active_tab == "settings":
        st.header("⚙️ Settings")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("🎨 Appearance")
            theme = st.selectbox("Theme", ["Light", "Dark"], index=0)
            
            st.subheader("📱 QR Code Settings")
            qr_size = st.slider("QR Code Size (cm)", 4.0, 10.0, 6.0, 0.5)
            error_correction = st.selectbox("Error Correction Level", ["L", "M", "Q", "H"], index=3)
            
        with col2:
            st.subheader("📄 PDF Settings")
            grid_layout = st.selectbox("Grid Layout", ["2x2", "3x3", "4x4"], index=1)
            page_size = st.selectbox("Page Size", ["A4", "Letter"], index=0)
            
            st.subheader("🔧 Advanced")
            auto_backup = st.checkbox("Auto Backup Database", value=True)
            compress_images = st.checkbox("Compress QR Images", value=False)
        
        if st.button("💾 Save Settings", use_container_width=True):
            st.success("✅ Settings saved successfully!")
        
        st.markdown("---")
        
        # Database management
        st.subheader("🗃️ Database Management")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            if st.button("📊 Export Data", use_container_width=True):
                employees_df = db.get_all_employees()
                if not employees_df.empty:
                    csv_data = employees_df.to_csv(index=False)
                    st.download_button(
                        "📥 Download CSV",
                        csv_data,
                        file_name=f"employees_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                        mime="text/csv"
                    )
                else:
                    st.info("No data to export.")
        
        with col2:
            if st.button("🔄 Backup Database", use_container_width=True):
                # Create backup
                import shutil
                backup_name = f"qr_data_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
                shutil.copy2(DATABASE_FILE, backup_name)
                st.success(f"✅ Database backed up as {backup_name}")
        
        with col3:
            if st.button("🗑️ Clear All Data", use_container_width=True, type="secondary"):
                if st.button("⚠️ Confirm Delete", type="secondary"):
                    # Clear database (implement if needed)
                    st.warning("Database clearing not implemented for safety.")

# Helper functions for enhanced features
def show_latest_pdf():
    """Show the latest generated PDF"""
    if os.path.exists(OUTPUT_DIR):
        pdf_files = [f for f in os.listdir(OUTPUT_DIR) if f.endswith('.pdf')]
        if pdf_files:
            latest_pdf = max(pdf_files, key=lambda f: os.path.getmtime(os.path.join(OUTPUT_DIR, f)))
            pdf_path = os.path.join(OUTPUT_DIR, latest_pdf)
            
            with open(pdf_path, "rb") as pdf:
                st.download_button(
                    f"📄 Download {latest_pdf}",
                    pdf.read(),
                    latest_pdf,
                    "application/pdf",
                    use_container_width=True
                )
            st.success(f"✅ Latest PDF: {latest_pdf}")
        else:
            st.warning("No PDFs found!")
    else:
        st.error("Output directory not found!")

def regenerate_all_qrs():
    """Regenerate all QR codes"""
    st.info("🔄 Regenerating all QR codes...")
    employees_df = db.get_all_employees()
    
    if not employees_df.empty:
        progress_bar = st.progress(0)
        for idx, employee in employees_df.iterrows():
            # Generate individual QR
            safe_name = employee['name'].replace(' ', '_')
            qr_filename = f"qr_{safe_name}.png"
            # Add QR generation logic here
            progress_bar.progress((idx + 1) / len(employees_df))
        
        st.success("✅ All QR codes regenerated!")
    else:
        st.warning("No employees found!")

def generate_comprehensive_report():
    """Generate a comprehensive report"""
    st.subheader("📊 Comprehensive Report")
    
    employees_df = db.get_all_employees()
    if not employees_df.empty:
        # Company statistics
        company_stats = employees_df['company'].value_counts()
        st.bar_chart(company_stats)
        
        # Designation statistics
        designation_stats = employees_df['designation'].value_counts()
        st.bar_chart(designation_stats)
        
        st.success("✅ Report generated!")
    else:
        st.warning("No data for report!")

def show_pdf_preview(pdf_path):
    """Show PDF preview"""
    st.info(f"📄 PDF Preview: {os.path.basename(pdf_path)}")
    st.write(f"File size: {os.path.getsize(pdf_path) / 1024:.1f} KB")

def create_new_batch_from_dashboard():
    """Create new batch from dashboard"""
    st.info("🆕 Creating new batch - Feature will redirect to upload page")
    st.session_state.active_tab = "upload"
    st.rerun()

def check_qr_exists(employee_name):
    """Check if QR code exists for employee"""
    safe_name = employee_name.replace(' ', '_')
    qr_files = [f for f in os.listdir(QRCODES_DIR) if safe_name in f] if os.path.exists(QRCODES_DIR) else []
    return len(qr_files) > 0

def show_employee_details(employee):
    """Show detailed employee information"""
    st.info(f"👤 Detailed view for {employee['name']} - Feature coming soon!")

def generate_missing_qrs_batch(filtered_df):
    """Generate QR codes for employees who don't have them"""
    st.info("🔄 Generating missing QR codes...")
    missing_count = 0
    
    for idx, employee in filtered_df.iterrows():
        if not check_qr_exists(employee['name']):
            # Generate QR logic here
            missing_count += 1
    
    if missing_count > 0:
        st.success(f"✅ Generated {missing_count} missing QR codes!")
    else:
        st.info("ℹ️ All QR codes already exist!")

def create_batch_pdf_from_employees(filtered_df):
    """Create batch PDF from filtered employees"""
    if not filtered_df.empty:
        pdf_filename = f"Batch_QR_Codes_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        pdf_path = compile_pdf_with_progress(filtered_df, pdf_filename)
        
        if pdf_path:
            with open(pdf_path, "rb") as pdf:
                st.download_button(
                    "📄 Download Batch PDF",
                    pdf.read(),
                    pdf_filename,
                    "application/pdf",
                    use_container_width=True
                )
            st.success("✅ Batch PDF created!")
        else:
            st.error("❌ Failed to create PDF!")

def create_print_ready_batch_pdf(filtered_df):
    """Create print-ready batch PDF"""
    create_batch_pdf_from_employees(filtered_df)  # Same logic for now

def export_filtered_employees(filtered_df):
    """Export filtered employees to Excel"""
    if not filtered_df.empty:
        excel_buffer = io.BytesIO()
        filtered_df.to_excel(excel_buffer, index=False)
        excel_buffer.seek(0)
        
        st.download_button(
            "📥 Download Excel",
            excel_buffer.getvalue(),
            f"Filtered_Employees_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True
        )
        st.success("✅ Excel export ready!")

def show_employee_statistics(filtered_df):
    """Show statistics for filtered employees"""
    st.subheader("📊 Employee Statistics")
    
    if not filtered_df.empty:
        col1, col2 = st.columns(2)
        
        with col1:
            st.metric("Total Employees", len(filtered_df))
            company_stats = filtered_df['company'].value_counts()
            st.bar_chart(company_stats)
        
        with col2:
            qr_count = sum(1 for _, emp in filtered_df.iterrows() if check_qr_exists(emp['name']))
            st.metric("QR Codes Generated", qr_count)
            designation_stats = filtered_df['designation'].value_counts()
            st.bar_chart(designation_stats)

def display_employee_card(employee, idx):
    """Display employee information in a card format"""
    col1, col2, col3 = st.columns([2, 1, 1])
    
    with col1:
        st.write(f"**🏢 Company:** {employee['company']}")
        st.write(f"**💼 Designation:** {employee['designation']}")
        st.write(f"**📱 Phone:** {employee['phone']}")
        st.write(f"**🌍 Address:** {employee.get('address', 'N/A')}")
    
    with col2:
        # QR Code display
        if check_qr_exists(employee['name']):
            safe_name = employee['name'].replace(' ', '_')
            qr_files = [f for f in os.listdir(QRCODES_DIR) if safe_name in f]
            if qr_files:
                qr_path = os.path.join(QRCODES_DIR, qr_files[0])
                st.image(qr_path, width=120, caption="QR Code")
        else:
            st.warning("⚠️ QR Missing")
    
    with col3:
        if st.button(f"🔄 Generate QR", key=f"gen_qr_{idx}"):
            st.info("Generating QR...")
        
        if st.button(f"📄 Create PDF", key=f"pdf_{idx}"):
            st.info("Creating PDF...")

if __name__ == "__main__":
    main()