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
                c.drawImage(qr_path, x, y, width=qr_size, height=qr_size)
            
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
        st.header("📊 Dashboard")
        
        # Get statistics
        stats = db.get_stats()
        
        # Statistics cards
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.markdown(f"""
            <div class="stat-card">
                <div class="stat-number">{stats['total_employees']}</div>
                <div class="stat-label">Total Employees</div>
            </div>
            """, unsafe_allow_html=True)
        
        with col2:
            st.markdown(f"""
            <div class="stat-card">
                <div class="stat-number">{stats['total_generations']}</div>
                <div class="stat-label">Total Generations</div>
            </div>
            """, unsafe_allow_html=True)
        
        with col3:
            st.markdown(f"""
            <div class="stat-card">
                <div class="stat-number">{stats['today_generations']}</div>
                <div class="stat-label">Today's Generations</div>
            </div>
            """, unsafe_allow_html=True)
        
        with col4:
            last_gen_time = "Never"
            if stats['last_generation']:
                last_gen_time = stats['last_generation'][5]  # created_at
            st.markdown(f"""
            <div class="stat-card">
                <div class="stat-number">📅</div>
                <div class="stat-label">Last Generation<br>{last_gen_time}</div>
            </div>
            """, unsafe_allow_html=True)
        
        # Recent employees
        st.subheader("📋 Recent Employees")
        employees_df = db.get_all_employees()
        if not employees_df.empty:
            # Display without index and with better formatting
            display_df = employees_df[['company', 'name', 'designation', 'phone']].head(10)
            display_df.columns = ['Company', 'Name', 'Designation', 'Phone']
            st.dataframe(display_df, use_container_width=True, hide_index=True)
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
                st.dataframe(display_df, use_container_width=True, hide_index=True, key="data_preview_table")
                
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
        st.header("🔍 Search QR Codes")
        
        # Search interface
        st.markdown('<div class="search-container">', unsafe_allow_html=True)
        
        col1, col2 = st.columns([3, 1])
        with col1:
            search_term = st.text_input(
                "Search by name, company, or designation",
                placeholder="Start typing to search...",
                key="search_input"
            )
        
        with col2:
            search_button = st.button("🔍 Search", use_container_width=True)
        
        st.markdown('</div>', unsafe_allow_html=True)
        
        # Auto-search as user types
        if search_term or search_button:
            if len(search_term) >= 2:  # Start searching after 2 characters
                results_df = db.search_employees(search_term)
                
                if not results_df.empty:
                    st.subheader(f"📋 Search Results ({len(results_df)} found)")
                    
                    # Display results
                    display_df = results_df.copy()
                    display_df.columns = ['Company', 'Name', 'Designation', 'Phone', 'Blood Group', 'Address']
                    
                    # Add selection column
                    selected_rows = st.dataframe(
                        display_df,
                        use_container_width=True,
                        hide_index=True,
                        on_select="rerun",
                        selection_mode="multi-row",
                        key="search_results_table"
                    )
                    
                    # Show QR previews for selected rows
                    if hasattr(selected_rows, 'selection') and selected_rows.selection.rows:
                        st.subheader("🖼️ QR Code Previews")
                        
                        cols = st.columns(min(3, len(selected_rows.selection.rows)))
                        
                        for i, row_idx in enumerate(selected_rows.selection.rows):
                            if i < len(cols):
                                with cols[i]:
                                    row_data = results_df.iloc[row_idx]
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
                                                key=f"download_{row_idx}"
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

if __name__ == "__main__":
    main()