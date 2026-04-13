import streamlit as st
import tempfile

from master_extractor import process_files, merge_aadhaar
from validator import run_validations

st.set_page_config(page_title="KYC System", layout="wide")

st.title("📄 KYC Document Verification System")

# =========================
# FILE UPLOAD
# =========================
uploaded_files = st.file_uploader(
    "Upload PDF files",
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

    if not uploaded_files:
        st.warning("Please upload files first")
    else:
        file_paths = []

        for file in uploaded_files:
            with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
                tmp.write(file.read())
                file_paths.append(tmp.name)

        # 🔥 LOADING SPINNER
        with st.spinner("Processing documents... ⏳"):

            final_output = process_files(file_paths)

            # Aadhaar merge fix
            if "aadhaar" in final_output:
                final_output["aadhaar"] = merge_aadhaar(final_output["aadhaar"])

            validation = run_validations(final_output, user_type=user_type)

        st.success("Processing Complete ✅")

        # =========================
        # DISPLAY DATA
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
        st.subheader("✅ Validation Results")

        for k, v in validation.items():
            if isinstance(v, dict):
                color = "🟢" if v.get("status") else "🔴"
                st.write(f"{color} **{k}**: {v.get('reason')}")
            else:
                st.write(f"- **{k}**: {v}")
