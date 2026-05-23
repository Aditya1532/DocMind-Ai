from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for
)

import os
import json
from datetime import datetime

from config import (
    SECRET_KEY,
    UPLOAD_FOLDER,
    DOCS_DB,
    HISTORY_DB
)

from utils.file_handler import (
    save_uploaded_file,
    read_file_content
)

from services.gemini_service import (
    generate_documentation_bundle
)

from services.email_service import send_email


# -----------------------------------
# Flask App Initialization
# -----------------------------------

app = Flask(__name__)

app.config["SECRET_KEY"] = SECRET_KEY
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# Create upload folder if not exists
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


# -----------------------------------
# Helper Functions
# -----------------------------------

def load_json_data(file_path):

    try:

        with open(file_path, "r") as file:

            return json.load(file)

    except:

        return []


def save_json_data(file_path, data):

    with open(file_path, "w") as file:

        json.dump(data, file, indent=4)


# -----------------------------------
# Home Route
# -----------------------------------

@app.route("/")
def home():

    return render_template("index.html")


# -----------------------------------
# Generate Documentation Route
# -----------------------------------

@app.route("/generate-docs", methods=["POST"])
def generate_docs():

    try:

        # Form Data
        project_name = request.form.get("project_name")
        pr_text = request.form.get("pr_text")
        deployment_logs = request.form.get("deployment_logs")

        # Uploaded File
        uploaded_file = request.files.get("code_file")

        if not uploaded_file:

            return "No file uploaded."

        # Save File
        saved_file_path = save_uploaded_file(
            uploaded_file,
            app.config["UPLOAD_FOLDER"]
        )

        if not saved_file_path:

            return "Invalid file type."

        # Read Code Content
        code_content = read_file_content(saved_file_path)

        if not code_content:

            return "Failed to read uploaded file."

        # -----------------------------------
        # AI Generation
        # -----------------------------------

        generated_docs = generate_documentation_bundle(
            code_content,
            pr_text,
            deployment_logs
        )

        documentation = generated_docs["documentation"]

        readme = generated_docs["readme"]

        pr_summary = generated_docs["pr_summary"]

        deployment_summary = generated_docs["deployment_summary"]

        # Current Date
        generated_date = datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        )

        # -----------------------------------
        # Save To JSON Database
        # -----------------------------------

        docs_data = load_json_data(DOCS_DB)

        new_doc = {

            "project_name": project_name,
            "generated_date": generated_date,
            "documentation": documentation,
            "readme": readme,
            "pr_summary": pr_summary,
            "deployment_summary": deployment_summary
        }

        docs_data.append(new_doc)

        save_json_data(DOCS_DB, docs_data)

        # Save History
        history_data = load_json_data(HISTORY_DB)

        history_data.append({

            "project": project_name,
            "date": generated_date
        })

        save_json_data(HISTORY_DB, history_data)

        # -----------------------------------
        # Render Result Page
        # -----------------------------------

        return render_template(

            "result.html",

            project_name=project_name,
            generated_date=generated_date,
            documentation=documentation,
            readme=readme,
            pr_summary=pr_summary,
            deployment_summary=deployment_summary
        )

    except Exception as error:

        return f"Application Error: {error}"


# -----------------------------------
# Dashboard Route
# -----------------------------------

@app.route("/dashboard")
def dashboard():

    history = load_json_data(HISTORY_DB)

    return render_template(
        "dashboard.html",
        history=history
    )


# -----------------------------------
# View Specific Result
# -----------------------------------

@app.route("/result/<int:index>")
def view_result(index):

    docs_data = load_json_data(DOCS_DB)

    if index >= len(docs_data):

        return "Result not found."

    selected_doc = docs_data[index]

    return render_template(

        "result.html",

        project_name=selected_doc["project_name"],
        generated_date=selected_doc["generated_date"],
        documentation=selected_doc["documentation"],
        readme=selected_doc["readme"],
        pr_summary=selected_doc["pr_summary"],
        deployment_summary=selected_doc["deployment_summary"]
    )


# -----------------------------------
# Email Route
# -----------------------------------

@app.route("/send-email", methods=["POST"])
def email_docs():

    try:

        receiver_email = request.form.get("email")

        documentation = request.form.get("documentation")
        project_name = request.form.get("project_name", "Generated Documentation")
        generated_date = request.form.get("generated_date", "")
        readme = request.form.get("readme", "")
        pr_summary = request.form.get("pr_summary", "")
        deployment_summary = request.form.get("deployment_summary", "")

        email_body = f"""DocuMind AI Documentation

Project: {project_name}
Generated On: {generated_date}

TECHNICAL DOCUMENTATION
{documentation}

README SUMMARY
{readme}

PULL REQUEST SUMMARY
{pr_summary}

DEPLOYMENT CHANGES
{deployment_summary}
"""

        result = send_email(

            receiver_email,
            f"DocuMind AI Documentation - {project_name}",
            email_body
        )

        return render_template(
            "email_status.html",
            project_name=project_name,
            receiver_email=receiver_email,
            result=result
        )

    except Exception as error:

        return f"Email Error: {error}"


# -----------------------------------
# Run Flask App
# -----------------------------------

if __name__ == "__main__":

    app.run(debug=True, use_reloader=False)
