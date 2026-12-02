import os
import sqlite3
import smtplib
from email.message import EmailMessage
from datetime import datetime

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

try:
    from google import genai
except Exception:
    genai = None

load_dotenv()
DB_PATH = os.getenv("DATABASE_PATH", "buildmate.db")

st.set_page_config(
    page_title="BuildMate AI",
    page_icon="🏗️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
    .block-container {padding-top: 1.4rem; padding-bottom: 2rem;}
    [data-testid="stMetric"] {background: rgba(100,116,139,.08); padding: 14px; border-radius: 12px;}
    .hero {padding: 1.25rem 1.4rem; border-radius: 16px; background: linear-gradient(120deg,#10243a,#1d5270); color:white; margin-bottom:1rem;}
    .hero h1 {color:white; margin:0;}
    .hero p {color:#dbeafe; margin:.35rem 0 0 0;}
</style>
""", unsafe_allow_html=True)


def connect():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with connect() as conn:
        conn.execute("""
        CREATE TABLE IF NOT EXISTS leads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            name TEXT NOT NULL,
            phone TEXT NOT NULL,
            email TEXT,
            customer_type TEXT NOT NULL,
            requirement TEXT NOT NULL,
            budget TEXT,
            location TEXT,
            message TEXT,
            status TEXT NOT NULL DEFAULT 'New',
            assigned_to TEXT
        )
        """)
        conn.execute("""
        CREATE TABLE IF NOT EXISTS chat_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            question TEXT NOT NULL,
            answer TEXT NOT NULL
        )
        """)
        # Company information is separate from customer enquiries.
        conn.execute("""
        CREATE TABLE IF NOT EXISTS knowledge_base (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            active INTEGER NOT NULL DEFAULT 1,
            updated_at TEXT NOT NULL
        )
        """)


def add_lead(data):
    with connect() as conn:
        conn.execute("""
        INSERT INTO leads
        (created_at,name,phone,email,customer_type,requirement,budget,location,message,status,assigned_to)
        VALUES (?,?,?,?,?,?,?,?,?,'New','')
        """, (
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            data["name"], data["phone"], data["email"], data["customer_type"],
            data["requirement"], data["budget"], data["location"], data["message"]
        ))


def get_leads():
    with connect() as conn:
        return pd.read_sql_query("SELECT * FROM leads ORDER BY id DESC", conn)


def update_lead(lead_id, status, assigned_to):
    with connect() as conn:
        conn.execute(
            "UPDATE leads SET status=?, assigned_to=? WHERE id=?",
            (status, assigned_to, int(lead_id))
        )


def log_chat(question, answer):
    with connect() as conn:
        conn.execute(
            "INSERT INTO chat_logs (created_at,question,answer) VALUES (?,?,?)",
            (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), question, answer)
        )


def get_knowledge_items(active_only=False):
    query = "SELECT * FROM knowledge_base"
    if active_only:
        query += " WHERE active=1"
    query += " ORDER BY category, title"
    with connect() as conn:
        return pd.read_sql_query(query, conn)


def add_knowledge_item(category, title, content):
    with connect() as conn:
        conn.execute("""
            INSERT INTO knowledge_base (category, title, content, active, updated_at)
            VALUES (?, ?, ?, 1, ?)
        """, (
            category.strip(), title.strip(), content.strip(),
            datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ))


def update_knowledge_item(item_id, category, title, content, active):
    with connect() as conn:
        conn.execute("""
            UPDATE knowledge_base
            SET category=?, title=?, content=?, active=?, updated_at=?
            WHERE id=?
        """, (
            category.strip(), title.strip(), content.strip(), int(active),
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"), int(item_id)
        ))


def delete_knowledge_item(item_id):
    with connect() as conn:
        conn.execute("DELETE FROM knowledge_base WHERE id=?", (int(item_id),))


def send_email_notification(lead):
    host = os.getenv("SMTP_HOST")
    port = os.getenv("SMTP_PORT", "587")
    username = os.getenv("SMTP_USERNAME")
    password = os.getenv("SMTP_PASSWORD")
    recipient = os.getenv("NOTIFICATION_EMAIL")
    sender = os.getenv("SMTP_FROM", username)

    if not all([host, username, password, recipient, sender]):
        return False, "Email is not configured. Add SMTP settings to your .env file."

    msg = EmailMessage()
    msg["Subject"] = f"New BuildMate AI enquiry: {lead['name']}"
    msg["From"] = sender
    msg["To"] = recipient
    msg.set_content(
        f"""A new enquiry was submitted.

Name: {lead['name']}
Phone: {lead['phone']}
Email: {lead['email']}
Customer type: {lead['customer_type']}
Requirement: {lead['requirement']}
Budget: {lead['budget']}
Location: {lead['location']}
Message: {lead['message']}
"""
    )
    try:
        with smtplib.SMTP(host, int(port), timeout=15) as server:
            server.starttls()
            server.login(username, password)
            server.send_message(msg)
        return True, "Email notification sent."
    except Exception as exc:
        return False, f"Email could not be sent: {exc}"


def company_context():
    items = get_knowledge_items(active_only=True)
    if items.empty:
        verified_information = (
            "No verified company-specific information has been added to the Company Knowledge Base yet."
        )
    else:
        sections = []
        for _, item in items.iterrows():
            sections.append(
                f"Category: {item['category']}\n"
                f"Topic: {item['title']}\n"
                f"Verified company information: {item['content']}"
            )
        verified_information = "\n\n".join(sections)

    return f"""
You are BuildMate AI, a helpful customer enquiry assistant for a construction and real estate company.

GENERAL PURPOSE:
Help property buyers/sellers and construction clients understand the company's services and prepare enquiries.

VERIFIED COMPANY KNOWLEDGE BASE:
Use the following saved company information as the source of truth. If the answer is not present here, clearly say that the company team must confirm it.
{verified_information}

IMPORTANT RULES:
1. Do not invent company services, addresses, phone numbers, prices, property availability, project details, completion dates, approvals, guarantees, credentials, or policies.
2. Do not claim a service or project is offered unless it appears in the verified knowledge base.
3. If information is missing or unclear, say so and invite the customer to submit the Customer Enquiry Form.
4. You may ask a small number of relevant follow-up questions to understand the customer's requirement.
5. Do not expose internal records, other customers' enquiries, or private business information.
6. Do not provide legal, structural engineering, or financial advice. Suggest consulting a qualified professional for those matters.
7. Be polite, concise, and use simple language.
"""


def get_ai_answer(question):
    api_key = os.getenv("GEMINI_API_KEY")
    if genai and api_key:
        try:
            client = genai.Client(api_key=api_key)
            response = client.models.generate_content(
                model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
                contents=company_context() + "\nCustomer question: " + question
            )
            if response.text:
                return response.text
            return "I could not generate an answer just now. Please submit your details using the Customer Enquiry Form."
        except Exception as exc:
            return f"AI service error: {exc}\n\nYou can still submit your enquiry using the Customer Enquiry Form."
    return (
        "Thanks for contacting BuildMate AI. I can help route your construction or real estate enquiry. "
        "Please share whether you are interested in a property or a construction service, along with "
        "your location and requirements. For confirmed prices, availability and project details, our "
        "team will need to verify the latest information. You can submit your details using the Customer Enquiry Form."
    )


init_db()

with st.sidebar:
    st.title("🏗️ BuildMate AI")
    st.caption("Construction & Real Estate")
    page = st.radio(
        "Navigation",
        ["Overview", "New Enquiry", "AI Assistant", "Company Knowledge Base", "Lead Management"],
        label_visibility="collapsed"
    )
    st.divider()
    st.caption("MVP • Codenixia Round 1")
    st.caption("Demo build — add verified company details before public use.")

if page == "Overview":
    st.markdown("""
    <div class="hero">
      <h1>BuildMate AI</h1>
      <p>One workspace for construction enquiries, property leads and business communication.</p>
    </div>
    """, unsafe_allow_html=True)
    df = get_leads()
    total = len(df)
    new_count = int((df["status"] == "New").sum()) if total else 0
    active_count = int(df["status"].isin(["Contacted", "In Progress"]).sum()) if total else 0
    closed_count = int((df["status"] == "Closed").sum()) if total else 0
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total enquiries", total)
    c2.metric("New", new_count)
    c3.metric("In progress", active_count)
    c4.metric("Closed", closed_count)

    st.subheader("Recent enquiries")
    if df.empty:
        st.info("No enquiries yet. Add a test enquiry from the New Enquiry page.")
    else:
        st.dataframe(
            df[["id", "created_at", "name", "customer_type", "requirement", "status"]],
            use_container_width=True, hide_index=True
        )
        chart_data = df.groupby("status").size().reset_index(name="Enquiries")
        st.bar_chart(chart_data.set_index("status"))
    st.caption("Tip: submit a sample enquiry to see the dashboard update.")

elif page == "New Enquiry":
    st.title("Customer Enquiry Form")
    st.write("Capture a property enquiry or a construction service requirement.")
    with st.form("lead_form", clear_on_submit=True):
        c1, c2 = st.columns(2)
        name = c1.text_input("Customer name *")
        phone = c2.text_input("Phone number *")
        email = c1.text_input("Email address")
        customer_type = c2.selectbox("Customer type", ["Property buyer / seller", "Construction client"])
        requirement = st.selectbox("Requirement", [
            "Property purchase", "Property sale", "Property enquiry",
            "New construction", "Renovation", "Commercial construction",
            "Residential construction", "Other"
        ])
        c1, c2 = st.columns(2)
        budget = c1.text_input("Approximate budget (optional)")
        location = c2.text_input("Preferred location / site location")
        message = st.text_area("Additional details")
        submitted = st.form_submit_button("Submit enquiry", type="primary", use_container_width=True)

    if submitted:
        if not name.strip() or not phone.strip():
            st.error("Please enter the customer's name and phone number.")
        else:
            lead = {
                "name": name.strip(), "phone": phone.strip(), "email": email.strip(),
                "customer_type": customer_type, "requirement": requirement,
                "budget": budget.strip(), "location": location.strip(), "message": message.strip()
            }
            add_lead(lead)
            ok, msg = send_email_notification(lead)
            st.success("Enquiry saved successfully.")
            st.info(msg)
            st.caption("The enquiry is now available in Lead Management and the Overview dashboard.")

elif page == "AI Assistant":
    st.title("BuildMate AI Assistant")
    st.write("Ask questions about the company's verified construction and real estate information.")
    kb_count = len(get_knowledge_items(active_only=True))
    if kb_count == 0:
        st.warning("The Company Knowledge Base is empty. Add verified company details there so the assistant can answer company-specific questions. Until then, it will avoid guessing.")
    else:
        st.success(f"The AI Assistant can currently use {kb_count} active knowledge-base entr{'y' if kb_count == 1 else 'ies'}.")
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []
    for item in st.session_state.chat_history:
        with st.chat_message(item["role"]):
            st.markdown(item["content"])
    prompt = st.chat_input("Ask about company services, projects or property enquiries...")
    if prompt:
        st.session_state.chat_history.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        answer = get_ai_answer(prompt)
        st.session_state.chat_history.append({"role": "assistant", "content": answer})
        log_chat(prompt, answer)
        with st.chat_message("assistant"):
            st.markdown(answer)

elif page == "Company Knowledge Base":
    st.title("Company Knowledge Base")
    st.write(
        "This section is for the company owner or authorised staff to add verified company information. "
        "It is separate from the Customer Enquiry Form."
    )
    st.info(
        "Only add information confirmed by the company. Active entries are provided to Gemini when a customer asks a question."
    )

    with st.expander("➕ Add new company information", expanded=True):
        with st.form("add_knowledge_form", clear_on_submit=True):
            category = st.selectbox("Category", [
                "Company Profile", "Construction Services", "Real Estate Services",
                "Projects", "Service Areas", "Pricing", "Contact Details", "Business Hours",
                "Frequently Asked Questions", "Other"
            ])
            title = st.text_input("Information title", placeholder="e.g. Residential construction services")
            content = st.text_area(
                "Verified information",
                placeholder="Write the accurate company information here...",
                height=140
            )
            add_button = st.form_submit_button("Save to Knowledge Base", type="primary")
        if add_button:
            if not title.strip() or not content.strip():
                st.error("Please enter both an information title and the verified information.")
            else:
                add_knowledge_item(category, title, content)
                st.success("Company information saved. The AI Assistant can now use it.")
                st.rerun()

    st.divider()
    st.subheader("Saved company information")
    knowledge_df = get_knowledge_items()
    if knowledge_df.empty:
        st.warning("No company information has been added yet.")
    else:
        display_df = knowledge_df[["id", "category", "title", "active", "updated_at"]].copy()
        display_df["active"] = display_df["active"].map({1: "Active", 0: "Inactive"})
        st.dataframe(display_df, use_container_width=True, hide_index=True)

        item_ids = knowledge_df["id"].astype(int).tolist()
        selected_id = st.selectbox("Choose an entry to edit or delete", item_ids, format_func=lambda x: f"#{x} — {knowledge_df.loc[knowledge_df['id'] == x, 'title'].iloc[0]}")
        selected = knowledge_df[knowledge_df["id"] == selected_id].iloc[0]

        with st.expander("✏️ Edit selected information"):
            with st.form("edit_knowledge_form"):
                categories = [
                    "Company Profile", "Construction Services", "Real Estate Services",
                    "Projects", "Service Areas", "Pricing", "Contact Details", "Business Hours",
                    "Frequently Asked Questions", "Other"
                ]
                category_index = categories.index(selected["category"]) if selected["category"] in categories else len(categories) - 1
                edit_category = st.selectbox("Category", categories, index=category_index)
                edit_title = st.text_input("Information title", value=selected["title"])
                edit_content = st.text_area("Verified information", value=selected["content"], height=140)
                edit_active = st.checkbox("Active (allow AI to use this information)", value=bool(selected["active"]))
                update_button = st.form_submit_button("Update information", type="primary")
            if update_button:
                if not edit_title.strip() or not edit_content.strip():
                    st.error("Title and information cannot be empty.")
                else:
                    update_knowledge_item(selected_id, edit_category, edit_title, edit_content, edit_active)
                    st.success("Knowledge-base entry updated.")
                    st.rerun()

        with st.expander("🗑️ Delete selected information"):
            st.warning("Deleting an entry permanently removes it from the knowledge base. This does not delete customer enquiries.")
            confirm_delete = st.checkbox("I confirm that I want to delete this company information.", key="confirm_kb_delete")
            if st.button("Delete selected entry", disabled=not confirm_delete):
                delete_knowledge_item(selected_id)
                st.success("Knowledge-base entry deleted.")
                st.rerun()

elif page == "Lead Management":
    st.title("Lead Management")
    st.write("Review enquiries and update their follow-up status.")
    df = get_leads()
    if df.empty:
        st.info("No leads have been submitted yet.")
    else:
        search = st.text_input("Search by name, phone, requirement or location")
        view = df.copy()
        if search:
            mask = view.astype(str).apply(
                lambda col: col.str.contains(search, case=False, na=False)
            ).any(axis=1)
            view = view[mask]
        st.dataframe(view, use_container_width=True, hide_index=True)
        st.download_button(
            "Download enquiries as CSV",
            data=view.to_csv(index=False).encode("utf-8"),
            file_name="buildmate_enquiries.csv",
            mime="text/csv"
        )
        st.divider()
        st.subheader("Update an enquiry")
        lead_ids = df["id"].astype(int).tolist()
        selected_id = st.selectbox("Enquiry ID", lead_ids)
        current = df[df["id"] == selected_id].iloc[0]
        with st.form("update_lead"):
            status = st.selectbox(
                "Status", ["New", "Contacted", "In Progress", "Closed"],
                index=["New", "Contacted", "In Progress", "Closed"].index(current["status"])
            )
            assigned = st.text_input("Assigned employee", value=current["assigned_to"] or "")
            save = st.form_submit_button("Save changes", type="primary")
        if save:
            update_lead(selected_id, status, assigned)
            st.success(f"Enquiry #{selected_id} updated.")
            st.rerun()

st.divider()
st.caption(
    "BuildMate AI • MVP for demonstration. Before real customer deployment, add authentication, "
    "role-based access, secure hosting, backups and a privacy notice."
)
