import streamlit as st
import pandas as pd
import gspread
from google.oauth2.service_account import Credentials
import uuid
import os
from datetime import datetime
import time
from html import escape

# ==========================================
# 1. Configuration & Constants
# ==========================================
st.set_page_config(
    page_title="ระบบบริหารจัดการภารกิจ VIP Protection | ป.ป.ช.",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for modern VIP theme & dashboard styling
st.markdown("""
<style>
    /* ธีมสีพื้นหลังและตัวอักษรของระบบ VIP */
    .stApp {
        background-color: #F8FAFC;
        color: #0F172A;
        font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
    }
    
    /* ปุ่ม Primary Button - สี Deep Royal Navy ภูมิฐาน */
    button[kind="primary"] {
        background-color: #1E3A8A !important;
        border-color: #1E3A8A !important;
        color: #ffffff !important;
        font-weight: 600 !important;
        border-radius: 8px !important;
        box-shadow: 0 2px 4px rgba(30, 58, 138, 0.2);
    }
    button[kind="primary"]:hover {
        background-color: #1E40AF !important;
        border-color: #1E40AF !important;
    }

    /* ปรับแต่งการ์ด st.metric */
    [data-testid="stMetric"] {
        background-color: #ffffff;
        padding: 14px 18px;
        border-radius: 12px;
        border: 1px solid #e2e8f0;
        box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05);
    }
    [data-testid="stMetricLabel"] {
        font-weight: 600;
        color: #475569;
    }
    
    /* ปรับแต่ง container border */
    [data-testid="stVerticalBlockBorderWrapper"] {
        background-color: #ffffff;
        border-radius: 12px;
    }
</style>
""", unsafe_allow_html=True)

OFFICERS = [
    "นายวันพิทักษ์ วงค์มูล", "นายทรงพล เล็กพูนศักดิ์",
    "ร.ต.อ. วรดร ใสสุขล", "นายปริวรรตน์ จารุเศวตรัศมิ์", "นายไกรฤทธิ์ ศรีสูงเนิน",
    "นายวีรพจน์ สรรพากิจวัฒนา", "นางสาวพลชา กองจันทร์",
    "นายณัฐนันท์ อำม์พรพันธ์", "นายกมลนัทธ์ ศักดิ์สุวรรณ", "นายกฤตภาส เอี่ยมศรี",
    "นายอดิสร รัศมีพงศ์"
]

DAY_TYPES = ["วันทำงานปกติ (ในเวลา)", "วันทำงานปกติ (นอกเวลา)", "วันหยุด"]
DRESS_CODES = ["ชุดขาวปกติ", "ชุดขาวเต็มยศ", "ชุดสูท", "ชุดยุทธวิธี"]

THAI_MONTHS = [
    "", "มกราคม", "กุมภาพันธ์", "มีนาคม", "เมษายน", "พฤษภาคม", "มิถุนายน",
    "กรกฎาคม", "สิงหาคม", "กันยายน", "ตุลาคม", "พฤศจิกายน", "ธันวาคม"
]

# ==========================================
# 2. Database Connection
# ==========================================
@st.cache_resource
def init_connection_v3():
    scopes = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive"
    ]
    
    # 1. ลองอ่านจากไฟล์ Local ก่อน (สำหรับรันบนคอมพิวเตอร์ตัวเอง)
    if os.path.exists("service_account.json"):
        try:
            credentials = Credentials.from_service_account_file("service_account.json", scopes=scopes)
            client = gspread.authorize(credentials)
            sheet = client.open("VIP_Security_Tracking").sheet1 
            return sheet
        except Exception as e:
            st.error(f"❌ ไม่สามารถเชื่อมต่อ Google Sheets (Local) ได้: {e}")
            return None
            
    # 2. ลองอ่านจาก Streamlit Secrets (สำหรับรันบน Cloud ออนไลน์ 24 ชม.)
    elif "gcp_service_account" in st.secrets:
        try:
            # ใช้ st.secrets ซึ่งเก็บเป็น dictionary ได้เลย
            credentials = Credentials.from_service_account_info(st.secrets["gcp_service_account"], scopes=scopes)
            client = gspread.authorize(credentials)
            sheet = client.open("VIP_Security_Tracking").sheet1 
            return sheet
        except Exception as e:
            st.error(f"❌ ไม่สามารถเชื่อมต่อ Google Sheets (Cloud) ได้: {e}")
            return None
            
    else:
        st.error("❌ ไม่พบไฟล์ service_account.json หรือการตั้งค่า Secrets กรุณาตรวจสอบ")
        return None

sheet = init_connection_v3()

@st.cache_data(ttl=60)
def get_data():
    if sheet is None:
        return pd.DataFrame(columns=["Mission ID", "Mission Name", "Date", "Time", "Day Type", "Officers", "Reporter", "Report Status", "Additional Details", "Approval Status", "Dress Code"])
    else:
        data = sheet.get_all_records()
        df = pd.DataFrame(data)
        if not df.empty:
            if 'Time' not in df.columns: df['Time'] = ''
            if 'Report Status' not in df.columns: df['Report Status'] = 'ยังไม่ส่ง'
            if 'Additional Details' not in df.columns: df['Additional Details'] = ''
            if 'Approval Status' not in df.columns: df['Approval Status'] = 'อนุมัติแล้ว'
            if 'Dress Code' not in df.columns:
                if 'การแต่งกาย' in df.columns:
                    df['Dress Code'] = df['การแต่งกาย']
                else:
                    df['Dress Code'] = 'ชุดสูท'
            
            # เติมค่าให้แถวเก่าที่ช่องใหม่ยังว่างอยู่
            df['Report Status'] = df['Report Status'].replace('', 'ยังไม่ส่ง')
            df['Report Status'] = df['Report Status'].fillna('ยังไม่ส่ง').astype(str)
            df['Approval Status'] = df['Approval Status'].replace('', 'อนุมัติแล้ว')
            df['Approval Status'] = df['Approval Status'].fillna('อนุมัติแล้ว').astype(str)
            df['Additional Details'] = df['Additional Details'].fillna('').astype(str)
            df['Dress Code'] = df['Dress Code'].replace('', 'ชุดสูท')
            df['Dress Code'] = df['Dress Code'].fillna('ชุดสูท').astype(str)
        else:
            df = pd.DataFrame(columns=["Mission ID", "Mission Name", "Date", "Time", "Day Type", "Officers", "Reporter", "Report Status", "Additional Details", "Approval Status", "Dress Code"])
        
        # จัดการข้อมูลเก่าใน DB ให้ตรงกับประเภทใหม่
        if not df.empty and 'Day Type' in df.columns:
            df['Day Type'] = df['Day Type'].replace(["วันหยุดเสาร์-อาทิตย์", "วันหยุดนักขัตฤกษ์"], "วันหยุด")
            df['Day Type'] = df['Day Type'].replace(["วันทำงานปกติ"], "วันทำงานปกติ (ในเวลา)")
            
        return df

# ==========================================
# 3. Helper Functions
# ==========================================
def to_thai_date(date_val):
    if pd.isna(date_val) or not date_val:
        return ""
    try:
        if isinstance(date_val, str):
            d = datetime.strptime(date_val.strip(), '%Y-%m-%d').date()
        else:
            d = date_val.date() if isinstance(date_val, datetime) else date_val
            
        year = d.year + 543
        month = THAI_MONTHS[d.month]
        day = d.day
        return f"{day} {month} {year}"
    except:
        return str(date_val)

def to_thai_month_year(date_str_yyyy_mm):
    try:
        y, m = date_str_yyyy_mm.split('-')
        return f"{THAI_MONTHS[int(m)]} {int(y) + 543}"
    except:
        return date_str_yyyy_mm
        
def thai_date_picker(label, default_date=None, key_prefix=""):
    st.markdown(f'<p style="font-size:14px; margin-bottom:5px;">{label}</p>', unsafe_allow_html=True)
    col1, col2, col3 = st.columns(3)
    
    today = datetime.today()
    if default_date is None:
        default_date = today.date()
        
    current_year_be = today.year + 543
    
    days = list(range(1, 32))
    default_day_idx = default_date.day - 1
    
    thai_months_list = THAI_MONTHS[1:] 
    default_month_idx = default_date.month - 1
    
    years_be = list(range(current_year_be - 5, current_year_be + 5))
    default_year_be = default_date.year + 543
    default_year_idx = years_be.index(default_year_be) if default_year_be in years_be else 5
    
    with col1:
        sel_day = st.selectbox("วัน", days, index=default_day_idx, key=f"{key_prefix}_day", label_visibility="collapsed")
    with col2:
        sel_month_str = st.selectbox("เดือน", thai_months_list, index=default_month_idx, key=f"{key_prefix}_month", label_visibility="collapsed")
    with col3:
        sel_year_be = st.selectbox("ปี (พ.ศ.)", years_be, index=default_year_idx, key=f"{key_prefix}_year", label_visibility="collapsed")
        
    sel_month = THAI_MONTHS.index(sel_month_str)
    sel_year_ce = sel_year_be - 543
    
    try:
        final_date = datetime(sel_year_ce, sel_month, sel_day).date()
        return final_date, None
    except ValueError:
        return None, "รูปแบบวันที่ไม่ถูกต้อง (เช่น 31 กุมภาพันธ์)"

def add_mission(name, date, time_val, day_type, officers, reporter, dress_code="ชุดสูท"):
    if not sheet:
        st.error("ไม่สามารถบันทึกได้: ยังไม่ได้เชื่อมต่อ Google Sheets")
        return
        
    mission_id = str(uuid.uuid4())
    clean_officers = [name.split(" (")[0] for name in officers]
    clean_reporter = reporter.split(" (")[0] if reporter else ""
    
    officers_str = ", ".join(clean_officers)
    
    # Logic การอนุมัติ
    today = datetime.today().date()
    approval_status = "รอเห็นชอบ" if date > today else "อนุมัติแล้ว"
    
    # Col 1-11: ID, Name, Date, Time, Day Type, Officers, Reporter, Report Status, Details, Approval, Dress Code
    row = [mission_id, name, str(date), str(time_val), day_type, officers_str, clean_reporter, "ยังไม่ส่ง", "", approval_status, dress_code]
    
    sheet.append_row(row)
    st.cache_data.clear()
    st.success("บันทึกข้อมูลลง Google Sheets สำเร็จ!")

def update_mission(mission_id, name, date, time_val, day_type, officers, reporter, dress_code="ชุดสูท"):
    if not sheet:
        st.error("ไม่สามารถอัปเดตได้: ยังไม่ได้เชื่อมต่อ Google Sheets")
        return
        
    clean_officers = [name.split(" (")[0] for name in officers]
    clean_reporter = reporter.split(" (")[0] if reporter else ""
    officers_str = ", ".join(clean_officers)
    
    cell = sheet.find(mission_id)
    if cell:
        row_idx = cell.row
        sheet.update(f"B{row_idx}:G{row_idx}", [[name, str(date), str(time_val), day_type, officers_str, clean_reporter]])
        sheet.update_cell(row_idx, 11, str(dress_code))
        st.cache_data.clear()
        st.success("อัปเดตข้อมูลใน Google Sheets สำเร็จ!")

def approve_mission(mission_id):
    if not sheet:
        st.error("ไม่สามารถอัปเดตได้: ยังไม่ได้เชื่อมต่อ Google Sheets")
        return
        
    cell = sheet.find(mission_id)
    if cell:
        row_idx = cell.row
        sheet.update(f"J{row_idx}", [["อนุมัติแล้ว"]])
        st.cache_data.clear()

def update_mission_details(mission_id, status, details):
    if not sheet:
        st.error("ไม่สามารถอัปเดตได้: ยังไม่ได้เชื่อมต่อ Google Sheets")
        return
        
    cell = sheet.find(mission_id)
    if cell:
        row_idx = cell.row
        sheet.update_cell(row_idx, 8, str(status))
        sheet.update_cell(row_idx, 9, str(details))
        st.cache_data.clear()
    else:
        st.error(f"ไม่พบ Mission ID: {mission_id} ในฐานข้อมูล")

def delete_mission(mission_id):
    if not sheet:
        st.error("ไม่สามารถลบได้: ยังไม่ได้เชื่อมต่อ Google Sheets")
        return
        
    cell = sheet.find(mission_id)
    if cell:
        sheet.delete_rows(cell.row)
        st.cache_data.clear()
        st.success("ลบข้อมูลจาก Google Sheets สำเร็จ!")

# ==========================================
# 4. ฟังก์ชันแสดงตาราง Dashboard (สามารถนำไปใช้ซ้ำได้)
# ==========================================
def build_upcoming_mission_card(row, is_next=False):
    def display_text(value, default="ยังไม่ระบุ"):
        if value is None or pd.isna(value):
            return default
        value = str(value).strip()
        return value or default

    date_label = to_thai_date(row.get("Date")) or "ยังไม่ระบุวันที่"
    time_label = display_text(row.get("Time"), "")[:5]
    when = f"{date_label} · {time_label} น." if time_label else f"{date_label} · ยังไม่ระบุเวลา"
    officers = [name.strip() for name in display_text(row.get("Officers"), "").split(",") if name.strip()]
    officers_label = f"เจ้าหน้าที่ปฏิบัติงาน · {len(officers)} คน" if officers else "เจ้าหน้าที่ปฏิบัติงาน"
    officers_html = "".join(f"<li>{escape(name)}</li>" for name in officers) or "<li>ยังไม่ระบุ</li>"
    label = "ภารกิจถัดไป" if is_next else "ภารกิจที่กำลังจะมาถึง"
    return "".join([
        '<article class="vip-upcoming-card" aria-label="ภารกิจวันที่ ', escape(when), '">',
        '<div class="vip-upcoming-top"><span class="vip-upcoming-label">📌 ', label, '</span>',
        '<span class="vip-upcoming-status">✓ อนุมัติแล้ว</span></div>',
        '<h3 class="vip-upcoming-title">', escape(display_text(row.get("Mission Name"), "ยังไม่ระบุชื่อภารกิจ")), '</h3>',
        '<div class="vip-upcoming-info">',
        '<div class="vip-upcoming-meta"><span aria-hidden="true">📅</span><div>',
        '<div class="vip-upcoming-meta-label">วัน / เวลา</div><strong class="vip-upcoming-datetime">', escape(when), '</strong></div></div>',
        '<div class="vip-upcoming-meta"><span aria-hidden="true">🏷️</span><div>',
        '<div class="vip-upcoming-meta-label">ประเภทวัน</div><div>', escape(display_text(row.get("Day Type"))), '</div></div></div>',
        '<div class="vip-upcoming-meta"><span aria-hidden="true">👔</span><div>',
        '<div class="vip-upcoming-meta-label">การแต่งกาย</div><div>', escape(display_text(row.get("Dress Code"), "ชุดสูท")), '</div></div></div></div>',
        '<div class="vip-upcoming-people">',
        '<div class="vip-upcoming-meta"><span aria-hidden="true">👮</span><div>',
        '<div class="vip-upcoming-meta-label">', officers_label, '</div><ul class="vip-upcoming-officers">', officers_html, '</ul></div></div>',
        '<div class="vip-upcoming-meta"><span aria-hidden="true">📝</span><div>',
        '<div class="vip-upcoming-meta-label">ผู้ทำรายงานผล</div><div class="vip-upcoming-reporter">', escape(display_text(row.get("Reporter"))), '</div></div></div>',
        '</div></article>',
    ])


def render_dashboard(df):
    if not df.empty:
        # 1. ส่วนตัวกรองข้อมูล (Filter Bar)
        df_filtered = df[df['Approval Status'] == 'อนุมัติแล้ว'].copy()
        if df_filtered.empty:
            st.info("ยังไม่มีภารกิจที่ได้รับการอนุมัติ")
            return
            
        df_filtered['Date_Obj'] = pd.to_datetime(df_filtered['Date'], errors='coerce')
        df_filtered['Month-Year'] = df_filtered['Date_Obj'].dt.strftime('%Y-%m')
        
        with st.container():
            col_filter1, col_filter2 = st.columns([1.2, 1])
            with col_filter1:
                filter_type = st.radio("🔍 มุมมองข้อมูล", ["สถิติสะสม (All-time)", "สถิติรายเดือน (Monthly)"], horizontal=True)
            with col_filter2:
                selected_thai_month = None
                if filter_type == "สถิติรายเดือน (Monthly)":
                    months_raw = sorted(df_filtered['Month-Year'].dropna().unique(), reverse=True)
                    if months_raw:
                        month_options = {raw: to_thai_month_year(raw) for raw in months_raw}
                        selected_thai_month = st.selectbox("📅 เลือกเดือน/ปี", list(month_options.values()))
                        selected_raw_month = [k for k, v in month_options.items() if v == selected_thai_month][0]
                        df_filtered = df_filtered[df_filtered['Month-Year'] == selected_raw_month]

        # 2. คำนวณค่าสถิติสำหรับ Key Metrics Cards ด้านบนสุด
        metric_label = f"ภารกิจเดือน{selected_thai_month}" if filter_type == "สถิติรายเดือน (Monthly)" and selected_thai_month else "ภารกิจสะสมทั้งหมด"
        total_missions_count = len(df_filtered)
        
        # นับภารกิจรอเห็นชอบ (Admin) ทั้งหมดในระบบ
        pending_approval_count = len(df[df['Approval Status'] == 'รอเห็นชอบ'])
        
        # นับค้างส่งรายงาน (จากภารกิจที่อนุมัติแล้วในช่วงที่เลือก)
        pending_reports_count = len(df_filtered[df_filtered['Report Status'] == 'ยังไม่ส่ง'])
        
        # ภารกิจล่าสุด (อ้างอิงจากวันที่ปฏิบัติงานจริง ที่ <= วันนี้)
        today = datetime.today().date()
        df_for_latest = df[df['Approval Status'] == 'อนุมัติแล้ว'].copy()
        df_for_latest['Date_Obj'] = pd.to_datetime(df_for_latest['Date'], errors='coerce').dt.date
        past_missions = df_for_latest[df_for_latest['Date_Obj'] <= today]
        
        if not past_missions.empty:
            past_missions = past_missions.sort_values(by=['Date', 'Time'], ascending=[False, False])
            latest_row = past_missions.iloc[0]
            latest_name = str(latest_row['Mission Name'])
            latest_date = to_thai_date(latest_row['Date'])
            latest_time = str(latest_row['Time'])[:5] if pd.notna(latest_row['Time']) and str(latest_row['Time']).strip() else ""
            latest_display = f"{latest_date}" + (f" เวลา {latest_time}" if latest_time else "")
        else:
            latest_name = "-"
            latest_display = "ยังไม่มีภารกิจ"

        # แสดงผล 4 Key Metrics Cards
        m_col1, m_col2, m_col3, m_col4 = st.columns(4)
        with m_col1:
            with st.container(border=True):
                st.metric(
                    label=f"🎯 {metric_label}",
                    value=f"{total_missions_count} ครั้ง",
                    delta="อนุมัติแล้ว",
                    delta_color="off"
                )
        with m_col2:
            with st.container(border=True):
                st.metric(
                    label="⏳ รอเห็นชอบ (Admin)",
                    value=f"{pending_approval_count} รายการ",
                    delta="รอดำเนินการ" if pending_approval_count > 0 else "เรียบร้อยทั้งหมด",
                    delta_color="inverse" if pending_approval_count > 0 else "normal"
                )
        with m_col3:
            with st.container(border=True):
                st.metric(
                    label="⚠️ ค้างส่งรายงาน",
                    value=f"{pending_reports_count} รายการ",
                    delta="รอส่งผลปฏิบัติงาน" if pending_reports_count > 0 else "ส่งครบถ้วนแล้ว",
                    delta_color="inverse" if pending_reports_count > 0 else "normal"
                )
        with m_col4:
            with st.container(border=True):
                display_latest = latest_name if len(latest_name) <= 18 else latest_name[:16] + "..."
                st.metric(
                    label="📌 ภารกิจล่าสุด",
                    value=display_latest,
                    delta=latest_display,
                    delta_color="off",
                    help=latest_name if len(latest_name) > 18 else None
                )

        st.write("") # เว้นระยะสายตา
        
        st.divider()
        # ==========================================
        # งานที่กำลังจะมาถึง (Upcoming Missions)
        # ==========================================
        st.subheader("🚀 งานที่กำลังจะมาถึง (Upcoming Missions)")
        
        upcoming_df = df_filtered.copy()
        upcoming_df['Date_Obj_DateOnly'] = pd.to_datetime(upcoming_df['Date'], errors='coerce').dt.date
        upcoming_df = upcoming_df[upcoming_df['Date_Obj_DateOnly'] >= today]
        
        # เรียงลำดับจากวันที่ใกล้จะถึงที่สุดขึ้นก่อน (Ascending)
        upcoming_df = upcoming_df.sort_values(by=['Date', 'Time'], ascending=[True, True])
        
        if not upcoming_df.empty:
            st.markdown("""
<style>
.vip-upcoming-card { font-family: 'Segoe UI', Tahoma, sans-serif; font-size: 14px; line-height: 1.65; color: #142438; background: #ffffff; border: 1px solid #dce3ed; border-radius: 9px; padding: 18px; margin-bottom: 14px; box-sizing: border-box; }
.vip-upcoming-card * { box-sizing: border-box; }
.vip-upcoming-card .vip-upcoming-top { display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 8px; margin-bottom: 10px; }
.vip-upcoming-card .vip-upcoming-label { color: #203e87; font-size: 12px; font-weight: 500; }
.vip-upcoming-card .vip-upcoming-status { color: #246247; background: #eaf5ee; font-size: 12px; padding: 3px 8px; border-radius: 5px; white-space: nowrap; }
.vip-upcoming-card h3.vip-upcoming-title { font-size: 15px; font-weight: 500; line-height: 1.65; margin: 0; padding: 0; white-space: pre-line; overflow-wrap: anywhere; }
.vip-upcoming-card .vip-upcoming-info { display: flex; flex-wrap: wrap; gap: 10px 18px; margin-top: 12px; padding: 12px 0; border-top: 1px solid #dce3ed; border-bottom: 1px solid #dce3ed; }
.vip-upcoming-card .vip-upcoming-meta { display: flex; align-items: flex-start; gap: 7px; min-width: 0; }
.vip-upcoming-card .vip-upcoming-meta > span { flex: none; }
.vip-upcoming-card .vip-upcoming-meta > div { min-width: 0; overflow-wrap: anywhere; }
.vip-upcoming-card .vip-upcoming-meta-label { color: #596779; font-size: 12px; }
.vip-upcoming-card .vip-upcoming-datetime { font-size: 14px; font-weight: 700; }
.vip-upcoming-card .vip-upcoming-people { display: grid; grid-template-columns: minmax(0, 1.35fr) minmax(0, 1fr); align-items: start; gap: 12px 22px; margin-top: 12px; }
.vip-upcoming-card ul.vip-upcoming-officers { list-style: none; padding: 0; margin: 2px 0 0; }
.vip-upcoming-card ul.vip-upcoming-officers li { padding: 0; margin: 0; }
.vip-upcoming-card .vip-upcoming-reporter { margin-top: 2px; }
@media (max-width: 560px) {
  .vip-upcoming-card { padding: 15px; }
  .vip-upcoming-card .vip-upcoming-info { flex-direction: column; gap: 9px; }
  .vip-upcoming-card .vip-upcoming-people { grid-template-columns: minmax(0, 1fr); }
}
</style>
""", unsafe_allow_html=True)
            for position, (_, mission) in enumerate(upcoming_df.iterrows()):
                st.markdown(build_upcoming_mission_card(mission, is_next=position == 0), unsafe_allow_html=True)
        else:
            st.info("🎉 ไม่มีภารกิจที่กำลังจะมาถึงในช่วงเวลานี้")

        # ==========================================
        # สถิติการปฏิบัติงาน (Leaderboard) - แบบเดิม 100%
        # ==========================================
        st.divider()
        st.subheader("🏆 สถิติการปฏิบัติงาน (Leaderboard)")
        
        stats = []
        for officer in OFFICERS:
            officer_missions = df_filtered[df_filtered['Officers'].fillna('').str.contains(officer)]
            total_missions = len(officer_missions)
            
            normal_inside = len(officer_missions[officer_missions['Day Type'] == 'วันทำงานปกติ (ในเวลา)'])
            normal_outside = len(officer_missions[officer_missions['Day Type'] == 'วันทำงานปกติ (นอกเวลา)'])
            
            holiday_days = len(officer_missions[officer_missions['Day Type'] == 'วันหยุด'])
            reports_done = len(df_filtered[df_filtered['Reporter'] == officer])
            stats.append({
                "ชื่อเจ้าหน้าที่": officer,
                "รวม": total_missions,
                "ปกติ (ในเวลา)": normal_inside,
                "ปกติ (นอกเวลา)": normal_outside,
                "วันหยุด": holiday_days,
                "ทำรายงาน": reports_done
            })
            
        stats_df = pd.DataFrame(stats)
        
        def highlight_min_red(s):
            is_min = s == s.min()
            return ['background-color: #ffcccc; color: black' if v else '' for v in is_min]

        def highlight_min_blue(s):
            is_min = s == s.min()
            return ['background-color: #cce5ff; color: black' if v else '' for v in is_min]
            
        def highlight_min_yellow(s):
            is_min = s == s.min()
            return ['background-color: #ffffe0; color: black' if v else '' for v in is_min]

        styled_df = (stats_df.style
                     .apply(highlight_min_red, subset=['วันหยุด'])
                     .apply(highlight_min_blue, subset=['ทำรายงาน'])
                     .apply(highlight_min_yellow, subset=['ปกติ (นอกเวลา)']))
        
        st.dataframe(
            styled_df,
            column_config={
                "ชื่อเจ้าหน้าที่": st.column_config.TextColumn("ชื่อเจ้าหน้าที่", width=220),
                "รวม": st.column_config.NumberColumn("รวม", width=75, alignment="center"),
                "ปกติ (ในเวลา)": st.column_config.NumberColumn("ปกติ (ในเวลา)", width=105, alignment="center"),
                "ปกติ (นอกเวลา)": st.column_config.NumberColumn("ปกติ (นอกเวลา)", width=115, alignment="center"),
                "วันหยุด": st.column_config.NumberColumn("วันหยุด", width=85, alignment="center"),
                "ทำรายงาน": st.column_config.NumberColumn("ทำรายงาน", width=90, alignment="center")
            },
            use_container_width=True,
            hide_index=True,
            height=500
        )
        
        st.markdown("""
        **คำอธิบายสีไฮไลท์ (ชี้เป้าคนที่ทำงานน้อยที่สุด):**
        - <span style="background-color:#ffffe0; color:black; padding:2px 5px;"> สีเหลืองอ่อน </span>: ผู้ที่มีสถิติออกเวร **ปกติ (นอกเวลา)** น้อยที่สุด
        - <span style="background-color:#ffcccc; color:black; padding:2px 5px;"> สีแดงอ่อน </span>: ผู้ที่มีสถิติออกเวร **วันหยุด** น้อยที่สุด
        - <span style="background-color:#cce5ff; color:black; padding:2px 5px;"> สีฟ้าอ่อน </span>: ผู้ที่มีสถิติ **การทำรายงาน** น้อยที่สุด
        """, unsafe_allow_html=True)

        # 5. ประวัติภารกิจ & ระบบติดตามรายงาน/เบิกจ่าย (มีทั้ง Interactive Editor และ Overview ไฮไลท์สี)
        st.divider()
        st.subheader("📋 ประวัติภารกิจและการติดตามรายงาน")
        
        history_df = df_filtered[['Mission ID', 'Mission Name', 'Date', 'Time', 'Day Type', 'Dress Code', 'Officers', 'Reporter', 'Report Status', 'Additional Details']].copy()
        history_df = history_df.sort_values(by=['Date', 'Time'], ascending=[True, True])
        history_df.reset_index(drop=True, inplace=True)
        history_df['Date'] = history_df['Date'].apply(to_thai_date)
        history_df['Time'] = history_df['Time'].fillna('').astype(str).apply(lambda x: x[:5] if x else "")
        history_df.rename(columns={
            "Mission Name": "ชื่อภารกิจ",
            "Date": "วันที่",
            "Time": "เวลา",
            "Day Type": "ประเภทวัน",
            "Dress Code": "การแต่งกาย",
            "Officers": "เจ้าหน้าที่ปฏิบัติงาน",
            "Reporter": "ผู้ทำรายงานผล",
            "Report Status": "สถานะรายงาน",
            "Additional Details": "รายละเอียดเพิ่มเติม/การเบิกจ่าย"
        }, inplace=True)
        
        tab_edit, tab_overview = st.tabs([
            "✏️ จัดการสถานะรายงาน & การเบิกจ่าย (Interactive Editor)", 
            "📑 ตารางภาพรวมพร้อมไฮไลท์สีสถานะ (Styler Overview)"
        ])
        
        with tab_edit:
            st.markdown("💡 **Tip:** ดับเบิ้ลคลิกที่ช่อง **'สถานะรายงาน'** หรือ **'รายละเอียดเพิ่มเติม/การเบิกจ่าย'** เพื่อแก้ไขข้อมูล แล้วกดปุ่มบันทึกด้านล่าง")
            
            edited_df = st.data_editor(
                history_df,
                column_config={
                    "Mission ID": None, # ซ่อนไอดีไว้ไม่ต้องให้ User เห็น
                    "ชื่อภารกิจ": st.column_config.TextColumn("ชื่อภารกิจ", width="large", disabled=True),
                    "วันที่": st.column_config.TextColumn("วันที่", disabled=True),
                    "เวลา": st.column_config.TextColumn("เวลา", disabled=True),
                    "ประเภทวัน": st.column_config.TextColumn("ประเภทวัน", disabled=True),
                    "การแต่งกาย": st.column_config.TextColumn("การแต่งกาย", width=95, disabled=True),
                    "เจ้าหน้าที่ปฏิบัติงาน": st.column_config.TextColumn("เจ้าหน้าที่ปฏิบัติงาน", width="large", disabled=True),
                    "ผู้ทำรายงานผล": st.column_config.TextColumn("ผู้ทำรายงานผล", disabled=True),
                    "สถานะรายงาน": st.column_config.SelectboxColumn("สถานะรายงาน", options=["ยังไม่ส่ง", "ส่งแล้ว"], disabled=False),
                    "รายละเอียดเพิ่มเติม/การเบิกจ่าย": st.column_config.TextColumn("รายละเอียดเพิ่มเติม/การเบิกจ่าย", width="large", disabled=False)
                },
                use_container_width=True,
                hide_index=True,
                key="report_editor"
            )
            
            if st.session_state.get("report_editor") and st.session_state["report_editor"]["edited_rows"]:
                if st.button("💾 ยืนยันการบันทึกการแก้ไขรายงาน", type="primary"):
                    changes_count = 0
                    edited_rows = st.session_state["report_editor"]["edited_rows"]
                    
                    for idx_str, changes in edited_rows.items():
                        idx = int(idx_str)
                        m_id = history_df.iloc[idx]['Mission ID']
                        new_status = changes.get("สถานะรายงาน", history_df.iloc[idx]['สถานะรายงาน'])
                        new_details = changes.get("รายละเอียดเพิ่มเติม/การเบิกจ่าย", history_df.iloc[idx]['รายละเอียดเพิ่มเติม/การเบิกจ่าย'])
                        
                        update_mission_details(m_id, new_status, new_details)
                        changes_count += 1
                    
                    if changes_count > 0:
                        st.success(f"อัปเดตข้อมูลรายงานสำเร็จ {changes_count} รายการ!")
                        del st.session_state["report_editor"]
                        st.cache_data.clear()
                        time.sleep(1)
                        st.rerun()
                        
        with tab_overview:
            overview_df = df_filtered[['Date', 'Time', 'Mission Name', 'Dress Code', 'Officers', 'Reporter', 'Report Status', 'Additional Details', 'Approval Status']].copy()
            overview_df = overview_df.sort_values(by=['Date', 'Time'], ascending=[True, True])
            overview_df.reset_index(drop=True, inplace=True)
            overview_df['Date'] = overview_df['Date'].apply(to_thai_date)
            overview_df['Time'] = overview_df['Time'].fillna('').astype(str).apply(lambda x: x[:5] if x else "")
            overview_df.rename(columns={
                "Mission Name": "ชื่อภารกิจ",
                "Date": "วันที่",
                "Time": "เวลา",
                "Dress Code": "การแต่งกาย",
                "Officers": "เจ้าหน้าที่ปฏิบัติงาน",
                "Reporter": "ผู้ทำรายงาน",
                "Report Status": "สถานะรายงาน",
                "Additional Details": "รายละเอียด/เบิกจ่าย",
                "Approval Status": "สถานะการอนุมัติ"
            }, inplace=True)
            
            def highlight_status(val):
                if val == "ยังไม่ส่ง":
                    return "background-color: #fee2e2; color: #991b1b; font-weight: 600;" # red highlight
                elif val == "ส่งแล้ว":
                    return "background-color: #dcfce7; color: #166534; font-weight: 600;" # green highlight
                elif val == "อนุมัติแล้ว":
                    return "background-color: #dcfce7; color: #166534; font-weight: 600;" # green highlight
                elif val == "รอเห็นชอบ":
                    return "background-color: #fef3c7; color: #92400e; font-weight: 600;" # amber highlight
                return ""
                
            styled_overview = overview_df.style
            if hasattr(styled_overview, 'map'):
                styled_overview = styled_overview.map(highlight_status, subset=['สถานะรายงาน', 'สถานะการอนุมัติ'])
            elif hasattr(styled_overview, 'applymap'):
                styled_overview = styled_overview.applymap(highlight_status, subset=['สถานะรายงาน', 'สถานะการอนุมัติ'])
                
            st.dataframe(styled_overview, use_container_width=True, hide_index=True)
            
            st.markdown("""
            **คำอธิบายสีสถานะ (Pandas Styler):**
            - <span style="background-color:#fee2e2; color:#991b1b; padding:2px 8px; border-radius:4px; font-weight:600;">ยังไม่ส่ง</span> : ไฮไลท์สีแดงเตือนความจำว่ายังค้างส่งรายงานผล
            - <span style="background-color:#dcfce7; color:#166534; padding:2px 8px; border-radius:4px; font-weight:600;">ส่งแล้ว</span> : ไฮไลท์สีเขียวแสดงว่าส่งรายงานผลเรียบร้อย
            - <span style="background-color:#dcfce7; color:#166534; padding:2px 8px; border-radius:4px; font-weight:600;">อนุมัติแล้ว</span> : ไฮไลท์สีเขียวแสดงว่าภารกิจผ่านการอนุมัติแล้ว
            - <span style="background-color:#fef3c7; color:#92400e; padding:2px 8px; border-radius:4px; font-weight:600;">รอเห็นชอบ</span> : ไฮไลท์สีส้มแสดงว่าภารกิจอยู่ระหว่างรอเห็นชอบ
            """, unsafe_allow_html=True)
        
    else:
        st.info("ยังไม่มีข้อมูลสำหรับแสดงสถิติ กรุณาบันทึกข้อมูลก่อน")

# ==========================================
# 5. UI Components (Main Structure)
# ==========================================

# ระบบล็อกรหัสผ่านสำหรับ Admin
if "is_admin" not in st.session_state:
    st.session_state["is_admin"] = False

with st.sidebar:
    st.markdown("### 🔐 เข้าสู่ระบบ Admin")
    if not st.session_state["is_admin"]:
        password_input = st.text_input("รหัสผ่านจัดการข้อมูล", type="password")
        # ใช้รหัสผ่านจาก Streamlit Secrets (ถ้าไม่มีให้ใช้ nacc1234 เป็นค่าเริ่มต้น)
        try:
            correct_password = st.secrets.get("admin_password", "nacc1234")
        except Exception:
            correct_password = "nacc1234"
        if st.button("เข้าสู่ระบบ"):
            if password_input == correct_password:
                st.session_state["is_admin"] = True
                st.rerun()
            elif password_input != "":
                st.error("รหัสผ่านไม่ถูกต้อง")
    else:
        st.success("✅ สถานะ: Admin")
        if st.button("ออกจากระบบ"):
            st.session_state["is_admin"] = False
            st.rerun()
            
    st.divider()
    
    # ถ้าเป็น Admin จะเห็นครบทุกเมนู, ถ้าไม่ใช่จะเห็นแค่ Dashboard
    if st.session_state["is_admin"]:
        menu = ["📊 ข้อมูลภารกิจ VIP Protection", "📝 ลงข้อมูลภารกิจ", "✅ ภารกิจรอเห็นชอบ", "✏️ การแก้ไข/ลบ", "🔔 แจ้งเตือน LINE"]
    else:
        menu = ["📊 ข้อมูลภารกิจ VIP Protection"]
        
    choice = st.radio("เมนูนำทาง", menu)

if choice == "📝 ลงข้อมูลภารกิจ" and st.session_state["is_admin"]:
    st.header("📝 ระบบจัดการภารกิจรักษาความปลอดภัย (Admin)")
    df = get_data()
    
    col_left, col_right = st.columns([1, 2.5])
    
    with col_left:
        st.subheader("✍️ ฟอร์มบันทึกภารกิจ")
        
        mission_name = st.text_area("ชื่อภารกิจ", height=100)
        
        date, date_error = thai_date_picker("วันที่ปฏิบัติงาน", key_prefix="entry")
        if date_error:
            st.error(date_error)
            
        time_val = st.time_input("เวลานัดหมาย / เวลาปฏิบัติงาน")
        day_type = st.selectbox("ประเภทวัน", DAY_TYPES)
        dress_code = st.selectbox("การแต่งกาย", DRESS_CODES)
        
        officer_stats = {}
        for officer in OFFICERS:
            if not df.empty:
                count = len(df[(df['Officers'].fillna('').str.contains(officer)) & (df['Day Type'] == day_type)])
            else:
                count = 0
            officer_stats[officer] = count
            
        sorted_officers = sorted(officer_stats.items(), key=lambda x: x[1])
        
        if day_type == "วันหยุด" or day_type == "วันทำงานปกติ (นอกเวลา)":
            top_3 = sorted_officers[:3]
            suggestion_text = ", ".join([f"**{name}** ({count} ครั้ง)" for name, count in top_3])
            st.info(f"💡 **Smart Suggestion:** ผู้ที่มีสถิติ **{day_type}** น้อยที่สุด 3 อันดับแรก คือ {suggestion_text}")
            
        dynamic_officer_options = [f"{name} ({day_type}: {count} ครั้ง)" for name, count in officer_stats.items()]
        selected_dynamic_officers = st.multiselect("เจ้าหน้าที่ปฏิบัติงาน", dynamic_officer_options)
        
        reporter_options = selected_dynamic_officers if selected_dynamic_officers else ["กรุณาเลือกเจ้าหน้าที่ปฏิบัติงานก่อน"]
        reporter = st.selectbox("ผู้ทำรายงานผล", options=reporter_options)
        
        submit = st.button("💾 บันทึกข้อมูล", type="primary")
        
        if submit:
            if not mission_name or not selected_dynamic_officers:
                st.error("กรุณากรอกข้อมูลให้ครบถ้วน")
            elif date_error:
                st.error("ไม่สามารถบันทึกได้ กรุณาตรวจสอบวันที่ให้ถูกต้อง")
            elif reporter == "กรุณาเลือกเจ้าหน้าที่ปฏิบัติงานก่อน":
                st.error("กรุณาระบุผู้ทำรายงานผล")
            else:
                add_mission(mission_name, date, time_val, day_type, selected_dynamic_officers, reporter, dress_code)
                st.rerun()

    with col_right:
        st.subheader("📊 สถิติการปฏิบัติงาน")
        render_dashboard(df)

elif choice == "✅ ภารกิจรอเห็นชอบ" and st.session_state["is_admin"]:
    st.header("✅ ระบบจัดการการอนุมัติภารกิจ (รอเห็นชอบ)")
    df = get_data()
    pending_df = df[df['Approval Status'] == 'รอเห็นชอบ'].copy()
    
    if not pending_df.empty:
        st.subheader(f"รายการที่รอเห็นชอบ ({len(pending_df)} รายการ)")
        st.caption("💡 Admin สามารถกดยืนยันเห็นชอบ, แก้ไขรายละเอียดภารกิจกรณีพิมพ์ผิด, หรือลบภารกิจได้ทันทีในหน้านี้")
        
        for idx, row in pending_df.iterrows():
            date_str = to_thai_date(row['Date'])
            time_str = str(row['Time'])[:5]
            time_display = f" เวลา {time_str}" if time_str else ""
            m_id = row['Mission ID']
            
            with st.container(border=True):
                col_info, col_actions = st.columns([3.2, 1.3])
                with col_info:
                    st.markdown(f"#### 📌 {row['Mission Name']}")
                    st.markdown(f"📅 **วัน/เวลา:** {date_str}{time_display} &nbsp;|&nbsp; 🏷️ **ประเภทวัน:** {row['Day Type']} &nbsp;|&nbsp; 👔 **การแต่งกาย:** {row.get('Dress Code', 'ชุดสูท')}")
                    st.markdown(f"👮 **เจ้าหน้าที่:** {row['Officers']}")
                    if row['Reporter']:
                        st.markdown(f"📝 **ผู้ทำรายงาน:** {row['Reporter']}")
                with col_actions:
                    st.write("")
                    if st.button("✅ ยืนยันเห็นชอบ", key=f"app_{m_id}", type="primary", use_container_width=True):
                        approve_mission(m_id)
                        st.rerun()
                    if st.button("🗑️ ลบภารกิจ", key=f"del_p_{m_id}", use_container_width=True):
                        delete_mission(m_id)
                        st.rerun()
                
                # ฟอร์มแก้ไขข้อมูลภารกิจรอเห็นชอบ (สำหรับแก้คำผิด/รายละเอียดก่อนอนุมัติ)
                with st.expander("✏️ แก้ไขข้อมูลภารกิจนี้ (กรณีพิมพ์ผิด)", expanded=False):
                    edit_name = st.text_area("ชื่อภารกิจ", value=row['Mission Name'], key=f"pname_{m_id}", height=80)
                    
                    try:
                        curr_d = datetime.strptime(str(row['Date']), '%Y-%m-%d').date()
                    except:
                        curr_d = datetime.today().date()
                        
                    try:
                        t_str = str(row['Time'])
                        curr_t = datetime.strptime(t_str[:8], '%H:%M:%S').time() if t_str else datetime.now().time()
                    except:
                        curr_t = datetime.now().time()
                        
                    edit_date, p_date_error = thai_date_picker("วันที่ปฏิบัติงาน", default_date=curr_d, key_prefix=f"pdate_{m_id}")
                    if p_date_error:
                        st.error(p_date_error)
                        
                    edit_time = st.time_input("เวลานัดหมาย / เวลาปฏิบัติงาน", value=curr_t, key=f"ptime_{m_id}")
                    
                    dt_idx = DAY_TYPES.index(row['Day Type']) if row['Day Type'] in DAY_TYPES else 0
                    edit_day_type = st.selectbox("ประเภทวัน", DAY_TYPES, index=dt_idx, key=f"pdt_{m_id}")
                    
                    curr_dc = row.get('Dress Code', 'ชุดสูท')
                    dc_idx = DRESS_CODES.index(curr_dc) if curr_dc in DRESS_CODES else 2
                    edit_dress_code = st.selectbox("การแต่งกาย", DRESS_CODES, index=dc_idx, key=f"pdc_{m_id}")
                    
                    c_officers = [x.strip() for x in str(row['Officers']).split(',')]
                    v_officers = [x for x in c_officers if x in OFFICERS]
                    edit_officers = st.multiselect("เจ้าหน้าที่ปฏิบัติงาน", OFFICERS, default=v_officers, key=f"poff_{m_id}")
                    
                    r_options = edit_officers if edit_officers else ["กรุณาเลือกเจ้าหน้าที่ปฏิบัติงานก่อน"]
                    r_idx = r_options.index(row['Reporter']) if row['Reporter'] in r_options else 0
                    edit_reporter = st.selectbox("ผู้ทำรายงานผล", options=r_options, index=r_idx, key=f"prep_{m_id}")
                    
                    if st.button("💾 บันทึกการแก้ไข", key=f"psave_{m_id}", type="primary"):
                        if not edit_name or not edit_officers:
                            st.error("กรุณากรอกข้อมูลให้ครบถ้วน")
                        elif p_date_error:
                            st.error("วันที่ไม่ถูกต้อง")
                        elif edit_reporter == "กรุณาเลือกเจ้าหน้าที่ปฏิบัติงานก่อน":
                            st.error("กรุณาระบุผู้ทำรายงานผล")
                        else:
                            update_mission(m_id, edit_name, edit_date, edit_time, edit_day_type, edit_officers, edit_reporter, edit_dress_code)
                            time.sleep(1)
                            st.rerun()
    else:
        st.success("🎉 ไม่มีภารกิจที่รอเห็นชอบในขณะนี้")

elif choice == "✏️ การแก้ไข/ลบ" and st.session_state["is_admin"]:
    st.header("✏️ แก้ไข / ลบ ข้อมูลภารกิจ (เฉพาะภารกิจที่อนุมัติแล้ว)")
    df = get_data()
    
    # 1. แยกตามสถานะอย่างเด็ดขาด: ดึงเฉพาะภารกิจที่มีสถานะ "อนุมัติแล้ว" เท่านั้น
    approved_df = df[df['Approval Status'] == 'อนุมัติแล้ว'].copy()
    
    if approved_df.empty:
        st.info("ยังไม่มีข้อมูลภารกิจที่ได้รับการอนุมัติในระบบ")
    else:
        approved_df['Date_Obj'] = pd.to_datetime(approved_df['Date'], errors='coerce').dt.date
        available_dates = sorted(approved_df['Date_Obj'].dropna().unique(), reverse=True)
        
        # 2. ระบบกรองข้อมูล 2 ชั้น: เลือกวันที่ก่อน เพื่อลดความยาวของ Dropdown
        st.subheader("🔍 ค้นหาภารกิจที่ต้องการจัดการ")
        
        today = datetime.today().date()
        default_search_date = today if today in available_dates else (available_dates[0] if len(available_dates) > 0 else today)
        
        col_step1, col_step2 = st.columns([1, 1.8])
        with col_step1:
            search_date = st.date_input("1. เลือกวันที่ปฏิบัติงาน", value=default_search_date)
            
        missions_on_date = approved_df[approved_df['Date_Obj'] == search_date].copy()
        
        with col_step2:
            if not missions_on_date.empty:
                missions_on_date = missions_on_date.sort_values(by=['Time'], ascending=True)
                mission_options = {}
                for i, (_, m_row) in enumerate(missions_on_date.iterrows(), start=1):
                    time_part = f" เวลา {str(m_row['Time'])[:5]}" if pd.notna(m_row['Time']) and str(m_row['Time']).strip() else ""
                    dress_part = f" | {m_row.get('Dress Code', 'ชุดสูท')}" if pd.notna(m_row.get('Dress Code')) and str(m_row.get('Dress Code')).strip() else ""
                    label = f"{i}. {m_row['Mission Name']}{time_part} ({m_row['Day Type']}{dress_part})"
                    mission_options[label] = m_row['Mission ID']
                
                selected_label = st.selectbox(
                    f"2. เลือกภารกิจในวันที่ {to_thai_date(search_date)} (พบ {len(missions_on_date)} รายการ)",
                    options=list(mission_options.keys())
                )
                selected_mission_id = mission_options[selected_label]
                selected_data = missions_on_date[missions_on_date['Mission ID'] == selected_mission_id].iloc[0]
            else:
                st.warning(f"⚠️ ไม่พบภารกิจ (ที่อนุมัติแล้ว) ในวันที่ {to_thai_date(search_date)}")
                selected_data = None
                if available_dates:
                    recent_thai = [to_thai_date(d) for d in available_dates[:4]]
                    st.caption(f"💡 วันที่มีภารกิจล่าสุดในระบบ: {', '.join(recent_thai)}")

        # แสดงฟอร์มแก้ไขข้อมูลเมื่อเลือกภารกิจแล้ว
        if selected_data is not None:
            st.divider()
            st.subheader(f"✍️ ฟอร์มแก้ไขข้อมูลภารกิจ: {selected_data['Mission Name']}")
            
            new_name = st.text_area("ชื่อภารกิจ", value=selected_data['Mission Name'], height=100)
            
            try:
                current_date = datetime.strptime(str(selected_data['Date']), '%Y-%m-%d').date()
            except:
                current_date = datetime.today().date()
                
            try:
                time_str = str(selected_data['Time'])
                current_time = datetime.strptime(time_str[:8], '%H:%M:%S').time() if time_str else datetime.now().time()
            except:
                current_time = datetime.now().time()

            new_date, date_error = thai_date_picker("วันที่ปฏิบัติงาน", default_date=current_date, key_prefix="edit")
            if date_error:
                st.error(date_error)
                
            new_time = st.time_input("เวลานัดหมาย / เวลาปฏิบัติงาน", value=current_time)
            
            new_day_type = st.selectbox("ประเภทวัน", DAY_TYPES, index=DAY_TYPES.index(selected_data['Day Type']) if selected_data['Day Type'] in DAY_TYPES else 0)
            
            current_dc = selected_data['Dress Code'] if 'Dress Code' in selected_data and selected_data['Dress Code'] else 'ชุดสูท'
            dc_idx = DRESS_CODES.index(current_dc) if current_dc in DRESS_CODES else 2
            new_dress_code = st.selectbox("การแต่งกาย", DRESS_CODES, index=dc_idx)
            
            current_officers = [x.strip() for x in str(selected_data['Officers']).split(',')]
            valid_current_officers = [x for x in current_officers if x in OFFICERS]
            new_officers = st.multiselect("เจ้าหน้าที่ปฏิบัติงาน (แก้ไข)", OFFICERS, default=valid_current_officers)
            
            options_for_reporter = new_officers if new_officers else ["กรุณาเลือกเจ้าหน้าที่ปฏิบัติงานก่อน"]
            if selected_data['Reporter'] in options_for_reporter:
                default_reporter_idx = options_for_reporter.index(selected_data['Reporter'])
            else:
                default_reporter_idx = 0
                
            new_reporter = st.selectbox("ผู้ทำรายงานผล (แก้ไข)", options=options_for_reporter, index=default_reporter_idx)
            
            col_btn1, col_btn2 = st.columns([1, 4])
            with col_btn1:
                update_btn = st.button("💾 บันทึกการแก้ไข", type="primary")
            with col_btn2:
                delete_btn = st.button("🗑️ ลบภารกิจนี้")
                
            if delete_btn:
                delete_mission(selected_mission_id)
                time.sleep(1)
                st.rerun()
                
            if update_btn:
                if options_for_reporter[0] == "กรุณาเลือกเจ้าหน้าที่ปฏิบัติงานก่อน":
                     st.error("กรุณาระบุเจ้าหน้าที่และผู้ทำรายงานผล")
                elif date_error:
                     st.error("ไม่สามารถบันทึกการแก้ไขได้ กรุณาตรวจสอบวันที่ให้ถูกต้อง")
                else:
                     update_mission(selected_mission_id, new_name, new_date, new_time, new_day_type, new_officers, new_reporter, new_dress_code)
                     time.sleep(1)
                     st.rerun()

elif choice == "🔔 แจ้งเตือน LINE" and st.session_state["is_admin"]:
    st.header("🔔 ระบบส่งแจ้งเตือนภารกิจเข้ากลุ่ม LINE (Admin)")
    
    st.markdown("""
    <div style="background-color: #F1F5F9; padding: 15px 20px; border-radius: 10px; border-left: 5px solid #1E3A8A; margin-bottom: 20px;">
        <h4 style="margin: 0; color: #1E3A8A;">🛡️ สถานะการเชื่อมต่อ LINE Messaging API</h4>
        <p style="margin: 5px 0 0 0; color: #475569; font-size: 14px;">
            • <b>บอท:</b> VIP Protection NACC (<code>@312kkkxs</code>)<br>
            • <b>กลุ่มเป้าหมาย:</b> เชื่อมต่อกลุ่มสำเร็จแล้ว<br>
            • <b>ระบบแจ้งเตือนอัตโนมัติ:</b> ทุกวัน เวลา 16:30 น. (แจ้งเตือนภารกิจวันพรุ่งนี้ที่อนุมัติแล้ว)
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    df = get_data()
    
    col1, col2 = st.columns([1, 1.3])
    
    with col1:
        st.subheader("⚙️ ตัวเลือกการส่งแจ้งเตือน")
        
        today_bkk = datetime.now().date()
        from datetime import timedelta
        tomorrow_bkk = today_bkk + timedelta(days=1)
        
        target_mode = st.radio("เลือกวันที่ต้องการแจ้งเตือน:", ["วันพรุ่งนี้", "วันนี้", "กำหนดวันที่เอง"])
        
        if target_mode == "วันพรุ่งนี้":
            selected_date = tomorrow_bkk
        elif target_mode == "วันนี้":
            selected_date = today_bkk
        else:
            selected_date = st.date_input("เลือกวันที่", value=tomorrow_bkk)
            
        is_tomorrow = (selected_date == tomorrow_bkk)
        
        st.divider()
        
        btn_send = st.button("🚀 ส่งข้อความแจ้งเตือนเข้ากลุ่ม LINE ทันที", type="primary", use_container_width=True)
        btn_test = st.button("🧪 ส่งข้อความทดสอบระบบ (Test Ping)", use_container_width=True)
        
    with col2:
        st.subheader("👁️ ข้อความที่จะส่ง (Preview)")
        
        records = df.to_dict('records') if not df.empty else []
        from notify_line import build_notification_message, send_line_push
        preview_text = build_notification_message(selected_date, records, is_tomorrow=is_tomorrow)
        
        st.text_area("ตัวอย่างข้อความ", value=preview_text or "", height=320, disabled=True)
        
    if btn_send:
        with st.spinner("กำลังส่งข้อความเข้ากลุ่ม LINE..."):
            from notify_line import build_notification_message, send_line_push
            records = df.to_dict('records') if not df.empty else []
            msg = build_notification_message(selected_date, records, is_tomorrow=is_tomorrow)
            success = send_line_push(msg)
            if success:
                st.success("🎉 ส่งข้อความแจ้งเตือนเข้ากลุ่ม LINE สำเร็จเรียบร้อยแล้ว!")
            else:
                st.error("❌ ไม่สามารถส่งข้อความได้ กรุณาตรวจสอบการตั้งค่า")
                
    if btn_test:
        with st.spinner("กำลังส่งข้อความทดสอบ..."):
            from notify_line import send_line_push
            th_now_str = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
            test_msg = f"🔔 [ทดสอบระบบ] การเชื่อมต่อ VIP Protection NACC\n⏰ วันที่-เวลา: {th_now_str}\n✅ ระบบทำงานปกติพร้อมส่งแจ้งเตือนครับ!"
            success = send_line_push(test_msg)
            if success:
                st.success("🎉 ส่งข้อความทดสอบเข้ากลุ่ม LINE สำเร็จเรียบร้อยแล้ว!")
            else:
                st.error("❌ ไม่สามารถส่งข้อความได้ กรุณาตรวจสอบการตั้งค่า")

elif choice == "📊 ข้อมูลภารกิจ VIP Protection":
    st.header("📊 สถิติภารกิจรักษาความปลอดภัย (Dashboard)")
    df = get_data()
    render_dashboard(df)
