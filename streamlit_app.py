import streamlit as st
import pandas as pd
import qrcode
from datetime import datetime
import sqlite3
from io import BytesIO
import base64
import uuid

# 🎓 Page Configuration
st.set_page_config(
    page_title="🎓 Smart Attendance System",
    page_icon="🎓",
    layout="wide"
)

# 🎨 Styling
st.markdown("""
<style>
    .main-header {
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        padding: 2rem;
        border-radius: 15px;
        color: white;
        text-align: center;
        margin-bottom: 2rem;
        box-shadow: 0 10px 30px rgba(0,0,0,0.2);
    }
    .success-box {
        background: #d4edda;
        border: 1px solid #c3e6cb;
        color: #155724;
        padding: 1rem;
        border-radius: 5px;
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)

# 🗄️ Database Setup
@st.cache_resource
def init_database():
    conn = sqlite3.connect('attendance.db', check_same_thread=False)
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            reg_no TEXT UNIQUE NOT NULL,
            department TEXT NOT NULL,
            parent_phone TEXT NOT NULL,
            barcode TEXT UNIQUE NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            date TEXT NOT NULL,
            time TEXT NOT NULL,
            status TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id) REFERENCES students (id)
        )
    ''')
    
    conn.commit()
    return conn

# 🔧 Helper Functions
def generate_qr_code(data):
    qr = qrcode.QRCode(version=1, box_size=10, border=5)
    qr.add_data(data)
    qr.make(fit=True)
    
    img = qr.make_image(fill_color="black", back_color="white")
    buffer = BytesIO()
    img.save(buffer, format='PNG')
    buffer.seek(0)
    
    return base64.b64encode(buffer.getvalue()).decode()

def generate_barcode():
    return str(uuid.uuid4())[:8].upper()

# 🎯 Main Application
def main():
    conn = init_database()
    
    # Header
    st.markdown("""
    <div class="main-header">
        <h1>🎓 Smart Attendance Management System</h1>
        <p>✨ Real-time QR Code Scanning • Professional Reports • Mobile Responsive</p>
        <p>📅 Today: """ + datetime.now().strftime('%B %d, %Y') + """ • 🕐 """ + datetime.now().strftime('%H:%M') + """</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Sidebar Navigation
    st.sidebar.title("🎯 Navigation")
    page = st.sidebar.selectbox("Choose Action", [
        "📊 Dashboard", 
        "👨‍🎓 Register Student", 
        "📷 QR Scanner", 
        "📈 Reports",
        "👥 All Students"
    ])
    
    # Page Routing
    if page == "📊 Dashboard":
        show_dashboard(conn)
    elif page == "👨‍🎓 Register Student":
        register_student(conn)
    elif page == "📷 QR Scanner":
        qr_scanner(conn)
    elif page == "📈 Reports":
        show_reports(conn)
    elif page == "👥 All Students":
        show_all_students(conn)

def show_dashboard(conn):
    st.header("📊 Dashboard Overview")
    
    # Statistics
    cursor = conn.cursor()
    total_students = cursor.execute("SELECT COUNT(*) FROM students").fetchone()[0]
    
    today = datetime.now().strftime('%Y-%m-%d')
    today_attendance = cursor.execute("SELECT COUNT(*) FROM attendance WHERE date=?", (today,)).fetchone()[0]
    present_count = cursor.execute("SELECT COUNT(*) FROM attendance WHERE date=? AND status='present'", (today,)).fetchone()[0]
    late_count = cursor.execute("SELECT COUNT(*) FROM attendance WHERE date=? AND status='late'", (today,)).fetchone()[0]
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("👨‍🎓 Total Students", total_students)
    with col2:
        st.metric("✅ Today's Attendance", today_attendance)
    with col3:
        st.metric("🟢 Present", present_count)
    with col4:
        st.metric("🟡 Late", late_count)
    
    # Recent Records
    st.subheader("📋 Recent Attendance Records")
    
    recent_data = pd.read_sql_query("""
        SELECT s.name, s.reg_no, s.department, a.date, a.time, a.status 
        FROM attendance a 
        JOIN students s ON a.student_id = s.id 
        ORDER BY a.created_at DESC 
        LIMIT 10
    """, conn)
    
    if not recent_data.empty:
        st.dataframe(recent_data, use_container_width=True)
    else:
        st.info("📊 No attendance records yet. Start by registering students!")

def register_student(conn):
    st.header("👨‍🎓 Register New Student")
    
    with st.form("student_form"):
        col1, col2 = st.columns(2)
        
        with col1:
            name = st.text_input("👤 Student Name")
            reg_no = st.text_input("🆔 Registration Number")
        
        with col2:
            department = st.selectbox("🏢 Department", [
                "Computer Science",
                "Electronics Engineering", 
                "Mechanical Engineering",
                "Civil Engineering",
                "Electrical Engineering"
            ])
            parent_phone = st.text_input("📱 Parent Phone")
        
        submitted = st.form_submit_button("✅ Register Student", use_container_width=True)
        
        if submitted:
            if name and reg_no and department and parent_phone:
                try:
                    barcode = generate_barcode()
                    cursor = conn.cursor()
                    
                    cursor.execute("""
                        INSERT INTO students (name, reg_no, department, parent_phone, barcode) 
                        VALUES (?, ?, ?, ?, ?)
                    """, (name, reg_no, department, parent_phone, barcode))
                    conn.commit()
                    
                    st.markdown(f"""
                    <div class="success-box">
                        <h3>✅ Registration Successful!</h3>
                        <p><strong>{name}</strong> has been registered successfully!</p>
                        <p><strong>Registration No:</strong> {reg_no}</p>
                        <p><strong>Barcode:</strong> {barcode}</p>
                    </div>
                    """, unsafe_allow_html=True)
                    
                    # Generate and show QR code
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.subheader("📱 QR Code")
                        qr_code = generate_qr_code(barcode)
                        st.image(f"data:image/png;base64,{qr_code}", width=300)
                        
                        st.download_button(
                            label="⬇️ Download QR Code",
                            data=base64.b64decode(qr_code),
                            file_name=f"{name.replace(' ', '_')}_QR.png",
                            mime="image/png"
                        )
                    
                    with col2:
                        st.subheader("📋 Student Details")
                        st.write(f"**Name:** {name}")
                        st.write(f"**Reg No:** {reg_no}")
                        st.write(f"**Department:** {department}")
                        st.write(f"**Phone:** {parent_phone}")
                        st.write(f"**Barcode:** `{barcode}`")
                
                except sqlite3.IntegrityError:
                    st.error("❌ Registration number already exists!")
                except Exception as e:
                    st.error(f"❌ Error: {e}")
            else:
                st.error("❌ Please fill all fields!")

def qr_scanner(conn):
    st.header("📷 QR Code Scanner")
    
    st.info("""
    📱 **How to scan:**
    1. Use your phone camera to scan the QR code
    2. Copy the text that appears
    3. Paste it below and click "Mark Attendance"
    """)
    
    scanned_code = st.text_input("🔍 Enter QR Code Data:")
    
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("✅ Mark Attendance", use_container_width=True):
            if scanned_code:
                cursor = conn.cursor()
                
                # Find student
                student = cursor.execute("SELECT * FROM students WHERE barcode=?", (scanned_code,)).fetchone()
                
                if student:
                    student_id, name, reg_no, department, parent_phone, barcode, created_at = student
                    
                    # Check if already marked today
                    today = datetime.now().strftime('%Y-%m-%d')
                    existing = cursor.execute("SELECT * FROM attendance WHERE student_id=? AND date=?", (student_id, today)).fetchone()
                    
                    if existing:
                        st.warning(f"⚠️ {name} already marked today!")
                    else:
                        # Mark attendance
                        current_time = datetime.now().strftime('%H:%M:%S')
                        hour = datetime.now().hour
                        
                        if hour <= 9:
                            status = 'present'
                        elif hour <= 10:
                            status = 'late'
                        else:
                            status = 'absent'
                        
                        cursor.execute("""
                            INSERT INTO attendance (student_id, date, time, status) 
                            VALUES (?, ?, ?, ?)
                        """, (student_id, today, current_time, status))
                        conn.commit()
                        
                        st.success(f"✅ Attendance marked for {name}")
                        st.balloons()
                        
                        col1, col2 = st.columns(2)
                        with col1:
                            st.write(f"**Name:** {name}")
                            st.write(f"**Status:** {status.upper()}")
                        with col2:
                            st.write(f"**Time:** {current_time}")
                            st.write(f"**Date:** {today}")
                else:
                    st.error("❌ Invalid QR code!")
            else:
                st.error("❌ Please enter QR code data!")
    
    with col2:
        if st.button("🔄 Clear", use_container_width=True):
            st.rerun()

def show_reports(conn):
    st.header("📈 Attendance Reports")
    
    # Date filter
    col1, col2 = st.columns(2)
    with col1:
        start_date = st.date_input("📅 Start Date", datetime.now())
    with col2:
        end_date = st.date_input("📅 End Date", datetime.now())
    
    # Generate report
    report_data = pd.read_sql_query("""
        SELECT s.name, s.reg_no, s.department, a.date, a.time, a.status 
        FROM attendance a 
        JOIN students s ON a.student_id = s.id 
        WHERE a.date BETWEEN ? AND ?
        ORDER BY a.date DESC, a.time DESC
    """, conn, params=[start_date.strftime('%Y-%m-%d'), end_date.strftime('%Y-%m-%d')])
    
    if not report_data.empty:
        st.subheader("📊 Statistics")
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("📋 Total Records", len(report_data))
        with col2:
            present_count = len(report_data[report_data['status'] == 'present'])
            st.metric("🟢 Present", present_count)
        with col3:
            late_count = len(report_data[report_data['status'] == 'late'])
            st.metric("🟡 Late", late_count)
        
        st.subheader("📋 Detailed Report")
        st.dataframe(report_data, use_container_width=True)
        
        # Download CSV
        csv = report_data.to_csv(index=False)
        st.download_button(
            label="📥 Download CSV",
            data=csv,
            file_name=f"attendance_report_{start_date}_to_{end_date}.csv",
            mime="text/csv"
        )
    else:
        st.info("📊 No records for selected date range.")

def show_all_students(conn):
    st.header("👥 All Students")
    
    students = pd.read_sql_query("SELECT * FROM students ORDER BY name", conn)
    
    if not students.empty:
        st.dataframe(students[['name', 'reg_no', 'department', 'parent_phone']], use_container_width=True)
        st.success(f"📊 Total: {len(students)} students")
    else:
        st.info("👥 No students registered yet.")

if __name__ == "__main__":
    main()
