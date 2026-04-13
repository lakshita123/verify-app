@echo off

set DOC_PATH=C:\kyc_docs

echo.
echo 📂 Converting images in %DOC_PATH%...
python image_to_pdf.py "%DOC_PATH%"

echo.
echo 🚀 Starting KYC App...
python -m streamlit run app.py

pause