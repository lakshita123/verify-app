from PIL import Image
import os


def convert_image_to_pdf(image_path):
    try:
        img = Image.open(image_path)

        # convert to RGB (important for PDF)
        if img.mode != "RGB":
            img = img.convert("RGB")

        pdf_path = image_path.rsplit(".", 1)[0] + ".pdf"

        img.save(pdf_path, "PDF", resolution=100.0)

        return pdf_path

    except Exception as e:
        print(f"Error converting {image_path}: {e}")
        return None


def convert_files_to_pdf(file_paths):
    converted_files = []

    for path in file_paths:
        ext = path.lower().split(".")[-1]

        if ext in ["jpg", "jpeg", "png"]:
            pdf_path = convert_image_to_pdf(path)
            if pdf_path:
                converted_files.append(pdf_path)
        else:
            # already pdf
            converted_files.append(path)

    return converted_files