import os
from werkzeug.utils import secure_filename
from config import ALLOWED_EXTENSIONS


# Check allowed file extensions
def allowed_file(filename):

    return (
        "." in filename and
        filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


# Save uploaded file
def save_uploaded_file(file, upload_folder):

    if file and allowed_file(file.filename):

        # Secure filename
        filename = secure_filename(file.filename)

        # Full file path
        file_path = os.path.join(upload_folder, filename)

        # Save file
        file.save(file_path)

        return file_path

    return None


# Read file content
def read_file_content(file_path):

    try:

        with open(file_path, "r", encoding="utf-8") as file:

            content = file.read()

        return content

    except Exception as error:

        print(f"Error reading file: {error}")

        return None


# Get file extension
def get_file_extension(filename):

    return filename.rsplit(".", 1)[1].lower()


# Delete uploaded file (optional cleanup)
def delete_file(file_path):

    try:

        if os.path.exists(file_path):

            os.remove(file_path)

            return True

    except Exception as error:

        print(f"Error deleting file: {error}")

    return False