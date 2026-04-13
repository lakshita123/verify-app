from PIL import Image
import os


def convert_image_to_pdf(image_path):
    try:
        img = Image.open(image_path)

        # ✅ HIGH QUALITY FIXES
        img = img.convert("RGB")
        img = img.resize((img.width * 2, img.height * 2))  # upscale

        pdf_path = os.path.splitext(image_path)[0] + ".pdf"

        img.save(pdf_path, "PDF", resolution=300.0)  # HIGH DPI

        print(f"✅ Converted: {image_path} → {pdf_path}")

    except Exception as e:
        print(f"❌ Error: {e}")

def process_folder(folder_path):
    files = os.listdir(folder_path)

    print(f"\n📂 Files found: {files}\n")

    for file in files:
        file_path = os.path.join(folder_path, file)

        if file.lower().endswith((".jpg", ".jpeg", ".png")):
            print(f"🔄 Processing: {file}")
            convert_image_to_pdf(file_path)

import sys

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("❌ Please provide folder path")
        exit()

    folder_path = sys.argv[1]

    print(f"📂 Converting images in: {folder_path}")

    process_folder(folder_path)