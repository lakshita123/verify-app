import streamlit as st
import os
import tempfile
import json
from master_extractor import process_files
from validator import run_validations


st.set_page_config(page_title="KYC System", layout="wide")

st.title("📄 KYC Document Verification System")

# =========================
# FILE UPLOAD
# =========================
uploaded_files = st.file_uploader(
    "Upload your documents",
    type=["pdf"],
    accept_multiple_files=True
)

# =========================
# USER TYPE
# =========================
user_type = st.selectbox(
    "Select User Type",
    ["vendor1", "vendor2", "recycler1", "recycler2"]
)

# =========================
# PROCESS BUTTON
# =========================



if st.button("Process Documents"):

    if not folder_path:
        st.warning("Please enter folder path")
    else:
        files = [
            os.path.join(folder_path, f)
            for f in os.listdir(folder_path)
            if f.lower().endswith(".pdf")
        ]

        final_output = process_files(files)
        validation = run_validations(final_output, user_type=user_type)

        st.success("Processing Complete ✅")
    '''
    if not uploaded_files:
        st.warning("Please upload files first")
    else:
        
        temp_files = []

        TEMP_DIR = tempfile.gettempdir()

        for file in uploaded_files:
            file_path = os.path.join(TEMP_DIR, file.name)  # ✅ keep original name

            with open(file_path, "wb") as f:
                f.write(file.read())

            temp_files.append(file_path)

        # =========================
        # RUN YOUR EXISTING LOGIC
        # =========================
        final_output = process_files(temp_files)
        validation = run_validations(final_output, user_type=user_type)

        st.success("Processing Complete ✅")'''
        
        # =========================
        # DISPLAY DATA (BULLETS)
        # =========================
            st.subheader("📌 Extracted Data")

        for doc, data in final_output.items():
            st.markdown(f"### {doc.upper()}")

            if isinstance(data, list):
                for item in data:
                    for k, v in item.items():
                        st.write(f"- **{k}**: {v}")
            else:
                for k, v in data.items():
                    st.write(f"- **{k}**: {v}")

        # =========================
        # VALIDATION RESULTS
        # =========================
        # =========================
        # VALIDATION RESULTS
        # =========================
        st.subheader("✅ Validation Results")

        for k, v in validation.items():
            if isinstance(v, dict):
                color = "🟢" if v.get("status") else "🔴"
                st.write(f"{color} **{k}**: {v.get('reason')}")
            else:
                st.write(f"- **{k}**: {v}")