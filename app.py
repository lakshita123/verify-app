import streamlit as st
import os
from master_extractor import process_files
from validator import run_validations
from master_extractor import merge_aadhaar


from image_to_pdf import process_folder

st.set_page_config(page_title="KYC System", layout="wide")

st.title("📄 KYC Document Verification System")

# =========================
# FOLDER INPUT
# =========================
#folder_path = st.text_input("Enter Document Folder Path", "C:\\kyc_docs")


uploaded_files = st.file_uploader(
    "Upload PDF files",
    type=["pdf"],
    accept_multiple_files=True
)

if uploaded_files:
    import tempfile

    file_paths = []

    for file in uploaded_files:
        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
        temp_file.write(file.read())
        file_paths.append(temp_file.name)

    final_output = process_files(file_paths)
    validation = run_validations(final_output, user_type=user_type)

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
        # ✅ STEP 1: Convert images → PDF
        process_folder(folder_path)

        # ✅ STEP 2: Collect PDFs
        files = [
            os.path.join(folder_path, f)
            for f in os.listdir(folder_path)
            if f.lower().endswith(".pdf")
        ]

        if not files:
            st.warning("No PDF files found after conversion")
        else:
            # ✅ STEP 3: Run your existing logic
            final_output = process_files(files)
            
            
            # ✅ FIX AADHAAR DUPLICATE
            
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