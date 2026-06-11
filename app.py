import streamlit as st
import pandas as pd
from datetime import datetime
from fpdf import FPDF
import io

# Set up page configuration
st.set_page_config(page_title="Kebabs Faktory Operations", page_icon="🥙", layout="wide")

# --- MOCK DATABASE (In production, connect this to Google Sheets via st.connection) ---
if 'submissions' not in st.session_state:
    st.session_state.submissions = pd.DataFrame(columns=["Timestamp", "Outlet", "Shift", "Task", "Status", "Staff"])

# Sample Checklist Items (You can easily move these to a Google Sheet later)
OPENING_TASKS = ["Switch on shawarma grills", "Sanitize all food prep stations", "Verify float in POS cash drawer", "Check marination inventory levels"]
CLOSING_TASKS = ["Turn off and clean grills", "Reconcile POS daily sales report", "Store remaining meats in chiller", "Lock back door and activate alarm"]
OUTLETS = ["Bugis", "Clementi", "Shenton Way", " Orchard"]

# --- URL PARAMETER ROUTING (Creates separate links) ---
query_params = st.query_params
view = query_params.get("view", "outlet") # Defaults to outlet view if no parameter is provided

# ---------------------------------------------------------
# VIEW 1: OUTLET CHECKLIST
# ---------------------------------------------------------
if view == "outlet":
    st.title("🥙 Kebabs Faktory - Outlet Operations Checklist")
    st.subheader("Daily Opening & Closing Logs")
    
    col1, col2, col3 = st.columns(3)
    with col1:
        selected_outlet = st.selectbox("Select Your Outlet", OUTLETS)
    with col2:
        shift = st.selectbox("Shift", ["Opening", "Closing"])
    with col3:
        staff_name = st.text_input("Staff Name / In-Charge")

    st.divider()
    
    tasks = OPENING_TASKS if shift == "Opening" else CLOSING_TASKS
    task_statuses = {}
    
    st.markdown(f"### 📋 {shift} Tasks for {selected_outlet}")
    for i, task in enumerate(tasks):
        task_statuses[task] = st.checkbox(task, key=f"task_{i}")
        
    st.divider()
    
    if st.button("Submit Checklist", type="primary"):
        if not staff_name:
            st.error("Please enter your name before submitting.")
        else:
            # Append data to the log
            new_records = []
            for task, completed in task_statuses.items():
                new_records.append({
                    "Timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "Outlet": selected_outlet,
                    "Shift": shift,
                    "Task": task,
                    "Status": "Completed" if completed else "Pending",
                    "Staff": staff_name
                })
            
            new_df = pd.DataFrame(new_records)
            st.session_state.submissions = pd.concat([st.session_state.submissions, new_df], ignore_index=True)
            st.success(f"🎉 {shift} checklist for {selected_outlet} successfully submitted!")

# ---------------------------------------------------------
# VIEW 2: HQ DASHBOARD
# ---------------------------------------------------------
elif view == "hq":
    st.title("📊 Kebabs Faktory HQ - Live Operations Snapshot")
    st.subheader("Real-time Operational Compliance & Delay Monitoring")
    
    # Metrics breakdown
    df = st.session_state.submissions
    total_submitted = len(df)
    pending_count = len(df[df["Status"] == "Pending"]) if total_submitted > 0 else 0
    
    m1, m2, m3 = st.columns(3)
    m1.metric("Total Tasks Logged", total_submitted)
    m2.metric("Flagged / Pending Items", pending_count, delta_color="inverse")
    m3.metric("Reporting Outlets today", df["Outlet"].nunique() if total_submitted > 0 else 0)
    
    st.divider()
    
    # Filter Controls
    st.markdown("### 🔍 Filter Logs")
    f_col1, f_col2 = st.columns(2)
    with f_col1:
        filter_outlet = st.multiselect("Filter by Outlet", OUTLETS, default=OUTLETS)
    with f_col2:
        filter_status = st.multiselect("Filter by Status", ["Completed", "Pending"], default=["Completed", "Pending"])
        
    if total_submitted > 0:
        filtered_df = df[(df["Outlet"].isin(filter_outlet)) & (df["Status"].isin(filter_status))]
        st.dataframe(filtered_df, use_container_width=True)
        
        # --- PDF REPORT GENERATION ---
        st.divider()
        st.markdown("### 🖨️ Export Executive Reports")
        
        def generate_pdf(data_frame):
            pdf = FPDF()
            pdf.add_page()
            pdf.set_font("Arial", "B", 16)
            pdf.cell(190, 10, "Kebabs Faktory - Operations Report", ln=True, align="C")
            pdf.set_font("Arial", "", 10)
            pdf.cell(190, 10, f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", ln=True, align="C")
            pdf.ln(10)
            
            # Table headers
            pdf.set_font("Arial", "B", 10)
            pdf.cell(40, 10, "Outlet", 1)
            pdf.cell(25, 10, "Shift", 1)
            pdf.cell(80, 10, "Task", 1)
            pdf.cell(25, 10, "Status", 1)
            pdf.ln()
            
            # Table rows
            pdf.set_font("Arial", "", 9)
            for _, row in data_frame.iterrows():
                pdf.cell(40, 8, str(row['Outlet']), 1)
                pdf.cell(25, 8, str(row['Shift']), 1)
                pdf.cell(80, 8, str(row['Task'])[:45], 1) # Trim if too long
                pdf.cell(25, 8, str(row['Status']), 1)
                pdf.ln()
                
            return pdf.output(dest="S").encode("latin-1")

        pdf_data = generate_pdf(filtered_df)
        
        st.download_button(
            label="📥 Download Daily/Weekly PDF Report",
            data=pdf_data,
            file_name=f"Kebabs_Faktory_Report_{datetime.now().strftime('%Y-%m-%d')}.pdf",
            mime="application/pdf"
        )
    else:
        st.info("No data submitted by outlets yet today.")