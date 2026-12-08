import streamlit as st
import sqlite3
import pandas as pd
from pathlib import Path
from contextlib import closing

DATABASE_PATH = Path(__file__).resolve().with_name("ARAI.db")

STUDENT_COLUMNS = {
    "sex": "TEXT",
    "birth_year": "INTEGER",
    "birth_date": "TEXT",
    "class_name": "TEXT",
    "nationality": "TEXT",
    "status": "TEXT",
    "village_settlement": "TEXT",
    "school_admission_no": "TEXT",
    "enrolment_date_status": "TEXT",
    "school_year_term": "TEXT",
    "guardian_caregiver": "TEXT",
    "current_arai_support": "TEXT",
    "staff_contact_review_date": "TEXT",
    "photo_file_path": "TEXT",
}

DATABASE_TABLES = [
    "students",
    "student_stories",
    "one_time_donations",
    "waitlist_students",
    "waitlist_student_stories",
    "waitlist_student_needs",
    "donors",
    "supports",
    "donor_communications",
    "payments",
    "photos",
    "organization_spending",
]

# Page Configuration
st.set_page_config(
    page_title="ARAI Management Dashboard",
    layout="wide"
)

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS students (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    sex TEXT,
    birth_year INTEGER,
    birth_date TEXT,
    class_name TEXT,
    nationality TEXT,
    status TEXT,
    village_settlement TEXT,
    school_admission_no TEXT,
    enrolment_date_status TEXT,
    school_year_term TEXT,
    guardian_caregiver TEXT,
    current_arai_support TEXT,
    staff_contact_review_date TEXT,
    photo_file_path TEXT
);
CREATE TABLE IF NOT EXISTS student_stories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER,
    public_display_name TEXT,
    short_introduction TEXT,
    interests_strengths TEXT,
    student_story TEXT,
    progress_achievements TEXT,
    hopes_goals TEXT,
    review_publication_status TEXT,
    FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS waitlist_students (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    sex TEXT,
    birth_year INTEGER,
    birth_date TEXT,
    class_name TEXT,
    nationality TEXT,
    status TEXT,
    village_settlement TEXT,
    school_admission_no TEXT,
    enrolment_date_status TEXT,
    school_year_term TEXT,
    guardian_caregiver TEXT,
    current_arai_support TEXT,
    staff_contact_review_date TEXT,
    photo_file_path TEXT
);
CREATE TABLE IF NOT EXISTS waitlist_student_stories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    waitlist_student_id INTEGER,
    story TEXT,
    FOREIGN KEY (waitlist_student_id) REFERENCES waitlist_students(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS waitlist_student_needs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    waitlist_student_id INTEGER,
    need TEXT,
    FOREIGN KEY (waitlist_student_id) REFERENCES waitlist_students(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS donors (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    donor_type TEXT,
    contact_person TEXT,
    email TEXT,
    phone TEXT,
    location TEXT,
    website TEXT,
    relationship_status TEXT,
    areas_of_interest TEXT,
    connection_to_arai TEXT,
    relationship_manager TEXT,
    communication_preferences TEXT,
    recognition_preference TEXT,
    relevant_notes TEXT
);
CREATE TABLE IF NOT EXISTS one_time_donations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    donor_id INTEGER,
    amount REAL,
    date_received TEXT,
    FOREIGN KEY (donor_id) REFERENCES donors(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS supports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    donor_id INTEGER,
    activity_programme TEXT,
    specific_purpose TEXT,
    amount_committed REAL,
    currency TEXT,
    amount_received REAL DEFAULT 0,
    outstanding_balance REAL,
    payment_status TEXT,
    FOREIGN KEY (donor_id) REFERENCES donors(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS donor_communications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    donor_id INTEGER,
    communication_date TEXT,
    communication_method TEXT,
    arai_team_member TEXT,
    summary_outcome TEXT,
    next_action TEXT,
    follow_up_deadline TEXT,
    responsible_person TEXT,
    action_status TEXT,
    related_documents TEXT,
    FOREIGN KEY (donor_id) REFERENCES donors(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS payments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    support_record_id INTEGER,
    date_received TEXT,
    amount REAL,
    currency TEXT,
    payment_method TEXT,
    transaction_reference TEXT,
    receipt_acknowledgement TEXT,
    payment_notes TEXT,
    FOREIGN KEY (support_record_id) REFERENCES supports(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS photos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER,
    file_path TEXT,
    caption TEXT,
    FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS organization_spending (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date_paid TEXT,
    activity_purpose TEXT,
    category TEXT,
    description TEXT,
    paid_to TEXT,
    amount REAL,
    currency TEXT,
    funding_source TEXT,
    payment_method_ref TEXT,
    paid_by TEXT,
    approved_by TEXT,
    receipt_evidence TEXT,
    notes TEXT
);
"""

# Helper function to get database connection
def get_connection():
    conn = sqlite3.connect(DATABASE_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.executescript(SCHEMA_SQL)
    columns_added = False
    for table_name in ("students", "waitlist_students"):
        existing_columns = {
            row[1] for row in conn.execute(f"PRAGMA table_info({table_name})")
        }
        for column, column_type in STUDENT_COLUMNS.items():
            if column not in existing_columns:
                conn.execute(f"ALTER TABLE {table_name} ADD COLUMN {column} {column_type}")
                columns_added = True
    if columns_added:
        conn.commit()
    return conn


STUDENT_EDIT_FIELDS = (
    ("name", "Full Name"),
    ("sex", "Sex"),
    ("birth_year", "Birth Year"),
    ("birth_date", "Full Birth Date"),
    ("class_name", "Class / Grade"),
    ("nationality", "Nationality"),
    ("status", "Care Circumstances"),
    ("village_settlement", "Village / Settlement"),
    ("school_admission_no", "School Admission Number"),
    ("enrolment_date_status", "Enrolment Date / Status"),
    ("school_year_term", "School Year and Term"),
    ("current_arai_support", "Current / Proposed ARAI Support"),
    ("staff_contact_review_date", "Staff Contact / Review Date"),
    ("photo_file_path", "Photo File Path"),
)


def render_student_edit_form(table_name, records, key_prefix):
    if table_name not in {"students", "waitlist_students"}:
        raise ValueError(f"Unsupported student table: {table_name}")

    if records.empty:
        st.info("There are no records to edit yet.")
        return

    record_options = {
        f"ID {row['id']}: {row['name']}": int(row["id"])
        for _, row in records.iterrows()
    }
    selected_label = st.selectbox(
        "Select a record to edit",
        list(record_options),
        key=f"{key_prefix}_record",
    )
    selected_id = record_options[selected_label]
    selected_record = records.loc[records["id"] == selected_id].iloc[0]

    with st.form(f"{key_prefix}_edit_form"):
        columns = st.columns(2)
        edited_values = {}
        for index, (column, label) in enumerate(STUDENT_EDIT_FIELDS):
            value = selected_record[column]
            initial_value = "" if pd.isna(value) else str(value)
            with columns[index % 2]:
                edited_values[column] = st.text_input(
                    label,
                    value=initial_value,
                    key=f"{key_prefix}_{selected_id}_{column}",
                )

        guardian = selected_record["guardian_caregiver"]
        edited_values["guardian_caregiver"] = st.text_area(
            "Guardian / Caregiver Details",
            value="" if pd.isna(guardian) else str(guardian),
            key=f"{key_prefix}_{selected_id}_guardian_caregiver",
        )

        submitted = st.form_submit_button("Save Record Changes")
        if submitted:
            name = edited_values["name"].strip()
            if not name:
                st.error("Full name is required.")
                return

            birth_year_text = edited_values["birth_year"].strip()
            try:
                birth_year = int(birth_year_text) if birth_year_text else None
            except ValueError:
                st.error("Birth year must be a whole number or left blank.")
                return

            update_columns = [
                column for column, _ in STUDENT_EDIT_FIELDS
            ] + ["guardian_caregiver"]
            values = [
                name if column == "name" else
                birth_year if column == "birth_year" else
                edited_values[column].strip() or None
                for column in update_columns
            ]
            values.append(selected_id)
            assignments = ", ".join(
                f"{column} = ?" for column in update_columns
            )

            with closing(get_connection()) as conn:
                cursor = conn.execute(
                    f"UPDATE {table_name} SET {assignments} WHERE id = ?",
                    values,
                )
                conn.commit()
                rows_updated = cursor.rowcount

            if rows_updated:
                st.success(f"Updated record ID {selected_id}.")
                st.rerun()
            else:
                st.error(f"Record ID {selected_id} could not be found.")


st.sidebar.title("ARAI Management Portal")

menu = st.sidebar.selectbox(
    "Select View / Action",
    [
        "Active Students",
        "Student Stories",
        "Waitlist Students",
        # Hidden from public navigation; uncomment when these pages are ready:
        # "Dashboard Overview",
        # "Donor CRM & Communications",
        # "Financial Commitments & Payments",
        # "Organization Spending",
        # "Database Tables",
        # "Delete Records",
        # "Database Import (Word/Batch)",
    ]
)

# ==========================================
# 1. DASHBOARD OVERVIEW
# ==========================================
if menu == "Dashboard Overview":
    st.title("African Refugees Alliance Initiative (ARAI)")
    st.markdown("Welcome to the local management portal. Use the sidebar to navigate between student records, donor management, financial commitments, and expense tracking.")
    
    conn = get_connection()
    try:
        active_count = pd.read_sql("SELECT COUNT(*) as count FROM students", conn).iloc[0]['count']
        waitlist_count = pd.read_sql("SELECT COUNT(*) as count FROM waitlist_students", conn).iloc[0]['count']
        donor_count = pd.read_sql("SELECT COUNT(*) as count FROM donors", conn).iloc[0]['count']
        expense_sum = pd.read_sql("SELECT SUM(amount) as total FROM organization_spending", conn).iloc[0]['total']
        expense_sum = expense_sum if expense_sum else 0.0
    except Exception as e:
        active_count, waitlist_count, donor_count, expense_sum = 0, 0, 0, 0.0
    conn.close()

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Active Students", active_count)
    col2.metric("Waitlist Students", waitlist_count)
    col3.metric("Registered Donors", donor_count)
    col4.metric("Total Expenses Logged", f"{expense_sum:,.2f}")

# ==========================================
# 2. ACTIVE STUDENTS
# ==========================================
elif menu == "Active Students":
    st.title("Active Students Management")
    
    tab1, tab2, tab3 = st.tabs(
        ["View Active Students", "Add New Student", "Edit Record"]
    )
    
    with tab1:
        conn = get_connection()
        df_students = pd.read_sql("SELECT * FROM students", conn)
        conn.close()
        
        if not df_students.empty:
            st.dataframe(df_students, use_container_width=True)
            
        else:
            info_msg = "No active students found in the database yet."
            st.info(info_msg)

    with tab3:
        st.subheader("Edit an Active Student Record")
        render_student_edit_form("students", df_students, "active_student_edit")
        
            
    with tab2:
        st.subheader("Enroll / Add a New Student")
        with st.form("add_student_form"):
            name = st.text_input("Full Name *")
            sex = st.selectbox("Sex", ["", "Male", "Female", "Other"])
            birth_year = st.number_input("Birth Year", min_value=1990, max_value=2026, value=2010, step=1)
            birth_date = st.text_input("Full Birth Date (if known, YYYY-MM-DD)")
            class_name = st.text_input("Class / Grade")
            nationality = st.text_input("Nationality")
            status = st.text_input("Care Circumstances (Restricted Staff Use)")
            village_settlement = st.text_input("Village / Settlement")
            school_admission_no = st.text_input("School & Admission Number")
            enrolment_date_status = st.text_input("Enrolment Date & Status (e.g., Current, Transferred)")
            school_year_term = st.text_input("School Year and Term")
            guardian_caregiver = st.text_area("Guardian / Caregiver Details (Private)")
            current_arai_support = st.text_input("Current ARAI Support Provided")
            staff_contact_review_date = st.text_input("Staff Contact & Review Date")
            photo_file_path = st.text_input("Photo File Path", value="default.jpg")
            
            submitted = st.form_submit_button("Save Active Student")
            if submitted:
                if name.strip():
                    conn = get_connection()
                    cursor = conn.cursor()
                    cursor.execute("""
                        INSERT INTO students (
                            name, sex, birth_year, birth_date, class_name, nationality, 
                            status, village_settlement, school_admission_no, enrolment_date_status, 
                            school_year_term, guardian_caregiver, current_arai_support, 
                            staff_contact_review_date, photo_file_path
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        name, sex, birth_year, birth_date, class_name, nationality,
                        status, village_settlement, school_admission_no, enrolment_date_status,
                        school_year_term, guardian_caregiver, current_arai_support,
                        staff_contact_review_date, photo_file_path
                    ))
                    conn.commit()
                    conn.close()
                    st.success(f"Successfully added active student: {name}!")
                else:
                    st.warning("Please provide at least the student's name.")

    

elif menu == "Student Stories":
    st.title("📖 Student Stories & Highlights")
    
    tab1, tab2 = st.tabs(["View Stories", "Add/Draft Story"])
    
    with tab1:
        conn = get_connection()
        # Join with students table to show the actual student name alongside their story
        query = """
            SELECT s.id AS story_id, st.name AS real_name, s.public_display_name, 
                   s.short_introduction, s.interests_strengths, s.student_story, 
                   s.progress_achievements, s.review_publication_status
            FROM student_stories s
            JOIN students st ON s.student_id = st.id
        """
        df_stories = pd.read_sql(query, conn)
        conn.close()
        
        if not df_stories.empty:
            st.dataframe(df_stories, use_container_width=True)
            
            # Expander to update publication status or delete a story
            with st.expander("⚙️ Manage Story Status / Records"):
                story_options = {f"Story ID {row['story_id']}: {row['public_display_name']} ({row['review_publication_status']})": row['story_id'] for _, row in df_stories.iterrows()}
                selected_story_label = st.selectbox("Select Story", list(story_options.keys()), key="select_story_manage")
                selected_story_id = story_options[selected_story_label]
                
                new_status = st.selectbox("Update Publication Status", ["Draft", "Review", "Published"], key="new_status_box")
                
                col1, col2 = st.columns(2)
                with col1:
                    if st.button("Update Status"):
                        conn = get_connection()
                        cursor = conn.cursor()
                        cursor.execute("UPDATE student_stories SET review_publication_status = ? WHERE id = ?", (new_status, selected_story_id))
                        conn.commit()
                        conn.close()
                        st.success(f"Status updated to '{new_status}'!")
                        st.rerun()
                with col2:
                    if st.button("Delete Story Record", type="primary"):
                        conn = get_connection()
                        cursor = conn.cursor()
                        cursor.execute("DELETE FROM student_stories WHERE id = ?", (selected_story_id,))
                        conn.commit()
                        conn.close()
                        st.success("Story record deleted.")
                        st.rerun()
        else:
            st.info("No student stories recorded yet.")
            
    with tab2:
        st.subheader("Draft New Student Story / Highlight")
        
        # Fetch active students to populate dropdown
        conn = get_connection()
        df_active_students = pd.read_sql("SELECT id, name FROM students", conn)
        conn.close()
        
        if not df_active_students.empty:
            student_dict = {row['name']: row['id'] for _, row in df_active_students.iterrows()}
            
            with st.form("add_story_form"):
                selected_student_name = st.selectbox("Select Active Student", list(student_dict.keys()))
                public_display_name = st.text_input("Public Display Name (e.g., Sarah M.)")
                short_introduction = st.text_area("Short Introduction / Bio")
                interests_strengths = st.text_area("Interests & Strengths")
                student_story = st.text_area("Full Student Story")
                progress_achievements = st.text_area("Progress & Achievements")
                hopes_goals = st.text_area("Hopes & Goals")
                review_publication_status = st.selectbox("Publication Status", ["Draft", "Review", "Published"])
                
                submitted = st.form_submit_button("Save Student Story")
                if submitted and public_display_name:
                    student_id = student_dict[selected_student_name]
                    conn = get_connection()
                    cursor = conn.cursor()
                    cursor.execute("""
                        INSERT INTO student_stories (
                            student_id, public_display_name, short_introduction, 
                            interests_strengths, student_story, progress_achievements, 
                            hopes_goals, review_publication_status
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        student_id, public_display_name, short_introduction,
                        interests_strengths, student_story, progress_achievements,
                        hopes_goals, review_publication_status
                    ))
                    conn.commit()
                    conn.close()
                    st.success(f"Successfully saved story for {public_display_name}!")
                    st.rerun()
        else:
            st.warning("Please add an active student in the 'Active Students' tab before drafting a story.")

# ==========================================
# 3. WAITLIST STUDENTS
# ==========================================
elif menu == "Waitlist Students":
    st.title("Waitlist Management")
    
    tab1, tab2, tab3 = st.tabs(
        ["View Waitlist", "Add to Waitlist", "Edit Record"]
    )
    
    with tab1:
        conn = get_connection()
        df_waitlist = pd.read_sql("SELECT * FROM waitlist_students", conn)
        conn.close()
        
        if not df_waitlist.empty:
            st.dataframe(df_waitlist, use_container_width=True)
            with st.expander("🗑️ Delete a Waitlist Record"):
                waitlist_options = {f"ID {row['id']}: {row['name']}": row['id'] for index, row in df_waitlist.iterrows()}
                
                selected_label = st.selectbox(
                    "Select Record to Delete", 
                    list(waitlist_options.keys()), 
                    key="del_waitlist_id"
                )
                
                if st.button("Confirm Permanent Delete", key="btn_del_waitlist"):
                    student_id_to_delete = waitlist_options[selected_label]
                    
                    conn = get_connection()
                    cursor = conn.cursor()
                    
                    # Execute delete and check rowcount
                    cursor.execute("DELETE FROM waitlist_students WHERE id = ?", (student_id_to_delete,))
                    rows_deleted = cursor.rowcount
                    conn.commit()
                    conn.close()
                    
                    if rows_deleted > 0:
                        st.success(f"Successfully deleted record ID {student_id_to_delete} from database!")
                        st.rerun()
                    else:
                        st.error(f"Error: Could not find record ID {student_id_to_delete} in database.")
        else:
            st.info("No waitlisted students recorded yet.")

    with tab3:
        st.subheader("Edit a Waitlist Record")
        render_student_edit_form("waitlist_students", df_waitlist, "waitlist_edit")
            
    with tab2:
        st.subheader("Add Candidate to Waitlist")
        with st.form("add_waitlist_form"):
            name = st.text_input("Full Name *")
            sex = st.selectbox("Sex", ["", "Male", "Female", "Other"], key="wl_sex")
            birth_year = st.number_input("Birth Year", min_value=1990, max_value=2026, value=2012, step=1, key="wl_by")
            birth_date = st.text_input("Full Birth Date (if known)", key="wl_bd")
            class_name = st.text_input("Target Class / Grade", key="wl_cls")
            nationality = st.text_input("Nationality", key="wl_nat")
            status = st.text_input("Care Circumstances", key="wl_status")
            village_settlement = st.text_input("Village / Settlement", key="wl_vill")
            school_admission_no = st.text_input("School Reference (if any)", key="wl_sch")
            enrolment_date_status = st.text_input("Waitlist Status / Date", value="Pending Assessment", key="wl_enr")
            school_year_term = st.text_input("School Year and Term", key="wl_term")
            guardian_caregiver = st.text_area("Guardian / Caregiver Details", key="wl_guard")
            current_arai_support = st.text_input("Proposed Support Needs", key="wl_supp")
            staff_contact_review_date = st.text_input("Review Date", key="wl_rev")
            photo_file_path = st.text_input("Photo File Path", value="default.jpg", key="wl_pho")
            
            submitted = st.form_submit_button("Save Waitlist Record")
            if submitted:
                if name.strip():
                    conn = get_connection()
                    cursor = conn.cursor()
                    cursor.execute("""
                        INSERT INTO waitlist_students (
                            name, sex, birth_year, birth_date, class_name, nationality, 
                            status, village_settlement, school_admission_no, enrolment_date_status, 
                            school_year_term, guardian_caregiver, current_arai_support, 
                            staff_contact_review_date, photo_file_path
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        name, sex, birth_year, birth_date, class_name, nationality,
                        status, village_settlement, school_admission_no, enrolment_date_status,
                        school_year_term, guardian_caregiver, current_arai_support,
                        staff_contact_review_date, photo_file_path
                    ))
                    conn.commit()
                    conn.close()
                    st.success(f"Successfully added {name} to the waitlist!")
                else:
                    st.warning("Please provide at least the student's name.")

# ==========================================
# 4. DONOR CRM & COMMUNICATIONS
# ==========================================
elif menu == "Donor CRM & Communications":
    st.title("Donor CRM & Communication Logs")
    
    tab1, tab2, tab3 = st.tabs(["View Donors", "Add Donor", "Log Communication"])
    
    with tab1:
        conn = get_connection()
        df_donors = pd.read_sql("SELECT * FROM donors", conn)
        conn.close()
        if not df_donors.empty:
            st.dataframe(df_donors, use_container_width=True)
        else:
            st.info("No donors recorded yet.")
            
    with tab2:
        st.subheader("Add New Donor Profile")
        with st.form("donor_reg_form"):
            name = st.text_input("Donor / Organization Name *")
            donor_type = st.selectbox("Donor Type", ["Individual", "Foundation", "Company", "Rotary Club", "Community Group", "Other"])
            contact_person = st.text_input("Contact Person & Position")
            email = st.text_input("Email Address")
            phone = st.text_input("Phone / WhatsApp")
            location = st.text_input("Location (Country & City)")
            website = st.text_input("Website")
            relationship_status = st.selectbox("Relationship Status", ["Potential donor", "In discussion", "Current donor", "Past donor", "Declined"])
            areas_of_interest = st.text_input("Areas of Interest (comma-separated)")
            connection_to_arai = st.text_input("Connection to ARAI")
            relationship_manager = st.text_input("Relationship Manager")
            communication_preferences = st.text_input("Communication Preferences")
            recognition_preference = st.selectbox("Recognition Preference", ["Publicly acknowledged", "Wishes to remain anonymous", "Permission not yet requested"])
            relevant_notes = st.text_area("Relevant Notes")
            
            submitted = st.form_submit_button("Save Donor")
            if submitted:
                if name.strip():
                    conn = get_connection()
                    cursor = conn.cursor()
                    cursor.execute("""
                        INSERT INTO donors (
                            name, donor_type, contact_person, email, phone, location, website,
                            relationship_status, areas_of_interest, connection_to_arai, 
                            relationship_manager, communication_preferences, recognition_preference, relevant_notes
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        name, donor_type, contact_person, email, phone, location, website,
                        relationship_status, areas_of_interest, connection_to_arai,
                        relationship_manager, communication_preferences, recognition_preference, relevant_notes
                    ))
                    conn.commit()
                    conn.close()
                    st.success(f"Successfully added donor: {name}!")
                else:
                    st.warning("Please provide a donor name.")
                    
    with tab3:
        st.subheader("Log Donor Interaction")
        conn = get_connection()
        donors_list = pd.read_sql("SELECT id, name FROM donors", conn)
        conn.close()
        
        if not donors_list.empty:
            donor_map = {row['name']: row['id'] for index, row in donors_list.iterrows()}
            with st.form("comm_log_form"):
                selected_donor_name = st.selectbox("Select Donor", list(donor_map.keys()))
                communication_date = st.date_input("Date of Interaction")
                communication_method = st.selectbox("Method", ["Email", "WhatsApp", "Phone", "Online meeting", "In-person meeting"])
                arai_team_member = st.text_input("ARAI Team Member")
                summary_outcome = st.text_area("Summary / Outcome")
                next_action = st.text_input("Next Action Required")
                follow_up_deadline = st.date_input("Follow-up Deadline")
                responsible_person = st.text_input("Responsible Person")
                action_status = st.selectbox("Action Status", ["Pending", "In progress", "Completed"])
                related_documents = st.text_input("Related Documents Reference")
                
                submitted = st.form_submit_button("Save Communication Log")
                if submitted:
                    donor_id = donor_map[selected_donor_name]
                    conn = get_connection()
                    cursor = conn.cursor()
                    cursor.execute("""
                        INSERT INTO donor_communications (
                            donor_id, communication_date, communication_method, arai_team_member,
                            summary_outcome, next_action, follow_up_deadline, responsible_person,
                            action_status, related_documents
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        donor_id, str(communication_date), communication_method, arai_team_member,
                        summary_outcome, next_action, str(follow_up_deadline), responsible_person,
                        action_status, related_documents
                    ))
                    conn.commit()
                    conn.close()
                    st.success("Successfully logged interaction!")
        else:
            st.info("Please add at least one donor before logging communications.")

# ==========================================
# 5. FINANCIAL COMMITMENTS & PAYMENTS
# ==========================================
elif menu == "Financial Commitments & Payments":
    st.title("Commitments & Payments Ledger")
    
    tab1, tab2 = st.tabs(["View Commitments", "Log Payment"])
    
    with tab1:
        conn = get_connection()
        df_supports = pd.read_sql("""
            SELECT s.id, d.name as donor_name, s.activity_programme, s.specific_purpose, 
                   s.amount_committed, s.currency, s.amount_received, s.outstanding_balance, s.payment_status 
            FROM supports s JOIN donors d ON s.donor_id = d.id
        """, conn)
        conn.close()
        if not df_supports.empty:
            st.dataframe(df_supports, use_container_width=True)
        else:
            st.info("No support commitments recorded yet.")
            
    with tab2:
        st.subheader("Record Payment Against Commitment")
        conn = get_connection()
        supports_list = pd.read_sql("""
            SELECT s.id, d.name || ' - ' || s.specific_purpose as details 
            FROM supports s JOIN donors d ON s.donor_id = d.id
        """, conn)
        conn.close()
        
        if not supports_list.empty:
            support_map = {row['details']: row['id'] for index, row in supports_list.iterrows()}
            with st.form("payment_form"):
                selected_support = st.selectbox("Select Commitment", list(support_map.keys()))
                date_received = st.date_input("Date Received")
                amount = st.number_input("Amount Received", min_value=0.0, step=10.0)
                currency = st.selectbox("Currency", ["CAD", "USD", "UGX", "EUR"])
                payment_method = st.selectbox("Payment Method", ["Bank transfer", "Mobile money", "Cash", "Cheque", "Other"])
                transaction_reference = st.text_input("Transaction Reference")
                receipt_acknowledgement = st.text_input("Receipt / Acknowledgement Details")
                payment_notes = st.text_area("Payment Notes")
                
                submitted = st.form_submit_button("Record Payment")
                if submitted:
                    support_id = support_map[selected_support]
                    conn = get_connection()
                    cursor = conn.cursor()
                    cursor.execute("""
                        INSERT INTO payments (
                            support_record_id, date_received, amount, currency, 
                            payment_method, transaction_reference, receipt_acknowledgement, payment_notes
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        support_id, str(date_received), amount, currency,
                        payment_method, transaction_reference, receipt_acknowledgement, payment_notes
                    ))
                    
                    # Update amount received and outstanding balance on support
                    cursor.execute("""
                        UPDATE supports 
                        SET amount_received = amount_received + ?,
                            outstanding_balance = amount_committed - (amount_received + ?)
                        WHERE id = ?
                    """, (amount, amount, support_id))
                    
                    conn.commit()
                    conn.close()
                    st.success("Successfully recorded payment and updated balance!")
        else:
            st.info("No commitments found. Please create a commitment record in the database first.")

# ==========================================
# 6. ORGANIZATION SPENDING
# ==========================================
elif menu == "Organization Spending":
    st.title("Organization Spending & Expenses")
    
    tab1, tab2 = st.tabs(["View Expenses", "Log Expense"])
    
    with tab1:
        conn = get_connection()
        df_expenses = pd.read_sql("SELECT * FROM organization_spending", conn)
        conn.close()
        if not df_expenses.empty:
            st.dataframe(df_expenses, use_container_width=True)
        else:
            st.info("No expenses logged yet.")
            
    with tab2:
        st.subheader("Record Organization Expense")
        with st.form("expense_form"):
            date_paid = st.date_input("Date Paid")
            activity_purpose = st.text_input("Activity / Purpose")
            category = st.selectbox("Category", ["Food", "School fees", "Materials", "Transport", "Repairs", "Training", "Other"])
            description = st.text_area("Description (include quantities)")
            paid_to = st.text_input("Paid To (Supplier / Person)")
            amount = st.number_input("Amount Paid", min_value=0.0, step=10.0)
            currency = st.selectbox("Currency", ["UGX", "CAD", "USD", "EUR"])
            funding_source = st.text_input("Funding Source (Donor name or General ARAI)")
            payment_method_ref = st.text_input("Payment Method & Reference")
            paid_by = st.text_input("Paid By (ARAI Staff)")
            approved_by = st.text_input("Approved By")
            receipt_evidence = st.text_input("Receipt / Evidence Reference")
            notes = st.text_area("Notes")
            
            submitted = st.form_submit_button("Save Expense Record")
            if submitted:
                conn = get_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO organization_spending (
                        date_paid, activity_purpose, category, description, paid_to, 
                        amount, currency, funding_source, payment_method_ref, 
                        paid_by, approved_by, receipt_evidence, notes
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    str(date_paid), activity_purpose, category, description, paid_to,
                    amount, currency, funding_source, payment_method_ref,
                    paid_by, approved_by, receipt_evidence, notes
                ))
                conn.commit()
                conn.close()
                st.success("Successfully logged expense record!")

# ==========================================
# 7. DATABASE IMPORT (WORD/BATCH)
# ==========================================
elif menu == "Database Import (Word/Batch)":
    st.title("Batch Import & Document Tools")
    st.markdown("Upload Word documents (`.docx`) containing existing tables to batch-import student or donor lists directly into `ARAI.db`.")
    
    uploaded_file = st.file_uploader("Upload Word Document (.docx)", type=["docx"])
    if uploaded_file is not None:
        st.success(f"File uploaded successfully: {uploaded_file.name}")
        st.info("Custom parsing logic for your specific Word table columns can be executed here.")

elif menu == "Delete Records":
    st.title("Delete Records")
    st.warning(
        "Deletion is permanent. Deleting a student or donor may also delete "
        "linked records where the database is configured to cascade deletes."
    )

    table_name = st.selectbox("Select a table", DATABASE_TABLES)

    conn = get_connection()
    try:
        df_records = pd.read_sql_query(
            f'SELECT * FROM "{table_name}" ORDER BY id',
            conn,
        )
    finally:
        conn.close()

    if df_records.empty:
        st.info(f"No records found in {table_name}.")
    else:
        st.dataframe(df_records, use_container_width=True)
        record_ids = [int(record_id) for record_id in df_records["id"]]

        with st.form("delete_record_form"):
            selected_id = st.selectbox("Record ID to delete", record_ids)
            confirmed = st.checkbox(
                f"I understand this permanently deletes record {selected_id} from {table_name}."
            )
            submitted = st.form_submit_button("Delete selected record", type="primary")

        if submitted:
            if not confirmed:
                st.error("Confirm the deletion before continuing.")
            else:
                conn = get_connection()
                try:
                    cursor = conn.execute(
                        f'DELETE FROM "{table_name}" WHERE id = ?',
                        (selected_id,),
                    )
                    if cursor.rowcount == 0:
                        st.error("That record no longer exists. Refresh and select another record.")
                    else:
                        conn.commit()
                        st.success(
                            f"Deleted record {selected_id} from {table_name}. "
                            "Any database-configured linked deletes were also applied."
                        )
                        st.rerun()
                except sqlite3.IntegrityError as error:
                    conn.rollback()
                    st.error(
                        "This record is still linked to other records that must be "
                        f"deleted first. Database details: {error}"
                    )
                finally:
                    conn.close()

elif menu == "Database Tables":
    st.title("Database Tables")
    st.markdown(
        "Browse the records stored in each table from the database setup. "
        "To remove a record, use **Delete Records** in the sidebar."
    )

    table_name = st.selectbox("Select a table to view", DATABASE_TABLES)
    conn = get_connection()
    try:
        df_records = pd.read_sql_query(
            f'SELECT * FROM "{table_name}" ORDER BY id',
            conn,
        )
    finally:
        conn.close()

    st.subheader(table_name.replace("_", " ").title())
    st.caption(f"{len(df_records)} record(s)")
    if df_records.empty:
        st.info(f"No records found in {table_name}.")
    else:
        st.dataframe(df_records, use_container_width=True)