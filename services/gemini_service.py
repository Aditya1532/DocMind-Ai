import ast
import json
import re

import google.generativeai as genai

from config import GEMINI_API_KEY


MODEL_NAME = "gemini-2.0-flash"


def generate_documentation_bundle(
    code_content,
    pr_text,
    deployment_logs
):
    local_sections = _build_local_sections(
        code_content,
        pr_text,
        deployment_logs
    )

    if not GEMINI_API_KEY:
        return _build_local_sections(
            code_content,
            pr_text,
            deployment_logs,
            reason="Gemini API key is not configured."
        )

    try:
        genai.configure(api_key=GEMINI_API_KEY)
        model = genai.GenerativeModel(MODEL_NAME)

        response = model.generate_content(
            _build_complete_prompt(
                code_content,
                pr_text,
                deployment_logs
            )
        )

        ai_text = getattr(response, "text", "").strip()

        if not ai_text:
            raise RuntimeError("Gemini returned an empty response.")

        local_sections["documentation"] = ai_text
        return local_sections

    except Exception as error:
        return _build_local_sections(
            code_content,
            pr_text,
            deployment_logs,
            reason=_friendly_ai_error(error)
        )


def generate_complete_documentation(
    code_content,
    pr_text,
    deployment_logs
):
    return generate_documentation_bundle(
        code_content,
        pr_text,
        deployment_logs
    )["documentation"]


def _build_complete_prompt(
    code_content,
    pr_text,
    deployment_logs
):
    return f"""
Analyze this project and generate polished hackathon-ready output.

Include these sections:
1. Technical Documentation
2. README Summary
3. Pull Request Summary
4. Deployment Analysis
5. Suggested Future Improvements

Keep the response practical, specific, and clearly formatted.

------------------------
CODE:
{code_content}

------------------------
PULL REQUEST:
{pr_text}

------------------------
DEPLOYMENT LOGS:
{deployment_logs}
"""


def _build_local_sections(
    code_content,
    pr_text,
    deployment_logs,
    reason=None
):
    code_content = code_content or ""
    pr_text = pr_text or ""
    deployment_logs = deployment_logs or ""
    analysis = _analyze_code(code_content)

    return {
        "documentation": _technical_documentation(analysis, reason),
        "readme": _readme_summary(analysis),
        "pr_summary": _pull_request_summary(pr_text, analysis),
        "deployment_summary": _deployment_summary(deployment_logs)
    }


def _friendly_ai_error(error):
    message = str(error)
    lower_message = message.lower()

    if "429" in message or "quota" in lower_message or "rate" in lower_message:
        return (
            "Gemini quota or rate limit reached. "
            "Offline demo documentation was generated for the prototype."
        )

    if "api_key" in lower_message or "permission" in lower_message:
        return (
            "Gemini authentication failed. "
            "Offline demo documentation was generated for the prototype."
        )

    return (
        "Gemini request failed. "
        "Offline demo documentation was generated for the prototype."
    )


def _analyze_code(code_content):
    analysis = {
        "line_count": len(code_content.splitlines()),
        "non_empty_line_count": len(
            [line for line in code_content.splitlines() if line.strip()]
        ),
        "language": _guess_language(code_content),
        "imports": [],
        "functions": [],
        "classes": [],
        "routes": [],
        "technologies": _detect_technologies(code_content),
        "data_shape": _detect_json_shape(code_content)
    }

    try:
        tree = ast.parse(code_content)
    except SyntaxError:
        return analysis

    visitor = _PythonCodeVisitor()
    visitor.visit(tree)

    analysis["imports"] = sorted(visitor.imports)
    analysis["functions"] = visitor.functions
    analysis["classes"] = visitor.classes
    analysis["routes"] = visitor.routes

    if visitor.imports:
        analysis["technologies"] = sorted(
            set(analysis["technologies"]) | _technologies_from_imports(visitor.imports)
        )

    return analysis


class _PythonCodeVisitor(ast.NodeVisitor):
    def __init__(self):
        self.imports = set()
        self.functions = []
        self.classes = []
        self.routes = []
        self._class_stack = []

    def visit_Import(self, node):
        for alias in node.names:
            self.imports.add(alias.name)

    def visit_ImportFrom(self, node):
        if node.module:
            self.imports.add(node.module)

    def visit_ClassDef(self, node):
        class_info = {
            "name": node.name,
            "line": node.lineno,
            "bases": [_node_name(base) for base in node.bases],
            "doc": ast.get_docstring(node),
            "methods": []
        }

        self.classes.append(class_info)
        self._class_stack.append(class_info)
        self.generic_visit(node)
        self._class_stack.pop()

    def visit_FunctionDef(self, node):
        self._visit_function(node, is_async=False)

    def visit_AsyncFunctionDef(self, node):
        self._visit_function(node, is_async=True)

    def _visit_function(self, node, is_async):
        function_info = {
            "name": node.name,
            "line": node.lineno,
            "args": _format_args(node.args),
            "doc": ast.get_docstring(node),
            "async": is_async
        }

        routes = _extract_routes(node.decorator_list)

        if self._class_stack:
            self._class_stack[-1]["methods"].append(function_info)
        else:
            self.functions.append(function_info)

        for route in routes:
            route["function"] = node.name
            self.routes.append(route)

        self.generic_visit(node)


def _extract_routes(decorators):
    routes = []

    for decorator in decorators:
        if not isinstance(decorator, ast.Call):
            continue

        func = decorator.func

        if not isinstance(func, ast.Attribute) or func.attr != "route":
            continue

        path = "unknown path"

        if decorator.args and isinstance(decorator.args[0], ast.Constant):
            path = decorator.args[0].value

        methods = ["GET"]

        for keyword in decorator.keywords:
            if keyword.arg == "methods":
                methods = _literal_list(keyword.value) or methods

        routes.append({
            "path": path,
            "methods": methods
        })

    return routes


def _literal_list(node):
    if isinstance(node, (ast.List, ast.Tuple)):
        return [
            item.value
            for item in node.elts
            if isinstance(item, ast.Constant)
        ]

    if isinstance(node, ast.Constant):
        return [node.value]

    return []


def _format_args(args):
    names = [arg.arg for arg in args.posonlyargs + args.args]

    if args.vararg:
        names.append(f"*{args.vararg.arg}")

    names.extend(arg.arg for arg in args.kwonlyargs)

    if args.kwarg:
        names.append(f"**{args.kwarg.arg}")

    return ", ".join(names)


def _node_name(node):
    try:
        return ast.unparse(node)
    except Exception:
        return getattr(node, "id", "unknown")


def _guess_language(code_content):
    stripped = code_content.strip()

    if not stripped:
        return "Unknown"

    if stripped.startswith("{") or stripped.startswith("["):
        return "JSON"

    if "def " in code_content or "import " in code_content or "@app.route" in code_content:
        return "Python"

    if stripped.startswith("#") or "\n## " in code_content:
        return "Markdown"

    return "Text"


def _detect_technologies(code_content):
    checks = [
        ("Flask", ["from flask", "import flask", "Flask("]),
        ("Gemini API", ["google.generativeai", "GenerativeModel", "generate_content"]),
        ("JSON storage", ["json.load", "json.dump", ".json"]),
        ("SMTP email", ["smtplib", "SMTP"]),
        ("File uploads", ["request.files", "secure_filename", "UPLOAD_FOLDER"]),
        ("Environment variables", ["dotenv", "os.getenv"]),
        ("HTML templates", ["render_template"])
    ]

    found = []
    lower_code = code_content.lower()

    for label, needles in checks:
        if any(needle.lower() in lower_code for needle in needles):
            found.append(label)

    return found


def _technologies_from_imports(imports):
    found = set()

    for import_name in imports:
        root = import_name.split(".")[0]

        if root == "flask":
            found.add("Flask")
        elif root == "google":
            found.add("Gemini API")
        elif root == "json":
            found.add("JSON storage")
        elif root == "smtplib":
            found.add("SMTP email")
        elif root == "dotenv":
            found.add("Environment variables")

    return found


def _detect_json_shape(code_content):
    try:
        parsed = json.loads(code_content)
    except Exception:
        return None

    if isinstance(parsed, dict):
        keys = ", ".join(list(parsed.keys())[:8])
        return f"JSON object with keys: {keys or 'none'}"

    if isinstance(parsed, list):
        return f"JSON array with {len(parsed)} item(s)"

    return f"JSON value of type {type(parsed).__name__}"


def _technical_documentation(analysis, reason):
    status = ""

    if reason:
        status = (
            "AI Status\n"
            f"{reason}\n\n"
        )

    return f"""{status}Technical Documentation

Project Overview
This project contains {analysis["non_empty_line_count"]} meaningful lines of {analysis["language"]} content. DocuMind analyzed the uploaded source and produced this prototype documentation locally so the workflow remains usable during API quota issues.

Detected Technologies
{_bullet_list(analysis["technologies"], "No framework-specific technology detected from this file.")}

Detected API Endpoints
{_format_routes(analysis["routes"])}

Functions and Responsibilities
{_format_functions(analysis["functions"])}

Classes
{_format_classes(analysis["classes"])}

Imports and Dependencies
{_bullet_list(analysis["imports"], "No imports detected.")}

Data Structure Notes
{analysis["data_shape"] or "No JSON data structure detected in the uploaded file."}

Code Flow
1. The application receives user input or uploaded content.
2. Core helper functions process the incoming data.
3. Route or service functions transform that data into user-facing output.
4. Results are shown through the prototype UI and can be stored for dashboard/history views.

Suggested Improvements
- Add retry/backoff for live AI calls.
- Cache generated documentation to avoid repeated quota usage.
- Keep this offline fallback enabled for demos and judging.
- Rotate exposed API keys before any public submission.
"""


def _readme_summary(analysis):
    return f"""README Summary

Project Description
DocuMind AI is a prototype documentation assistant that turns uploaded code, pull request notes, and deployment logs into structured engineering documentation.

Core Features
{_bullet_list([
    "Upload source files for analysis",
    "Generate technical documentation",
    "Create README-style summaries",
    "Summarize pull request context",
    "Analyze deployment logs",
    "Store generated history for dashboard review"
], "No features detected.")}

Detected Stack
{_bullet_list(analysis["technologies"], "Python-based prototype")}

How To Run
1. Install dependencies from requirements.txt.
2. Start the Flask app with python app.py.
3. Open http://127.0.0.1:5000/.
4. Upload a code file and submit PR/deployment context.

Prototype Note
The app can run with live Gemini output when quota is available and automatically falls back to local demo documentation when quota is exhausted.
"""


def _pull_request_summary(pr_text, analysis):
    notes = _summarize_lines(pr_text)

    return f"""Pull Request Summary

Summary
{notes}

Likely Areas Changed
{_bullet_list(_likely_change_areas(analysis), "General application logic")}

Review Checklist
- Confirm uploaded files are validated before processing.
- Confirm API errors are shown as friendly prototype output.
- Confirm generated history is saved correctly.
- Confirm secrets are not committed before submission.
"""


def _deployment_summary(deployment_logs):
    lines = _clean_lines(deployment_logs)
    warnings = [
        line for line in lines
        if re.search(r"error|failed|exception|warning|timeout|denied|quota", line, re.I)
    ][:8]

    return f"""Deployment Analysis

Deployment Summary
{_summarize_lines(deployment_logs, empty="No deployment logs were provided.")}

Detected Warnings or Errors
{_bullet_list(warnings, "No obvious errors detected in the provided logs.")}

Recommendations
- Keep a working demo mode available for judging.
- Add clear user-facing messages for quota, authentication, and network failures.
- Store logs with each generated document for traceability.
- Avoid relying on a single free-tier API quota during live demos.
"""


def _format_routes(routes):
    if not routes:
        return "- No Flask routes detected in the uploaded file."

    return "\n".join(
        f"- {', '.join(route['methods'])} {route['path']} -> {route['function']}()"
        for route in routes
    )


def _format_functions(functions):
    if not functions:
        return "- No top-level functions detected."

    rows = []

    for function in functions[:20]:
        prefix = "async " if function["async"] else ""
        args = function["args"]
        doc = f" - {function['doc']}" if function["doc"] else ""
        rows.append(
            f"- {prefix}{function['name']}({args}) at line {function['line']}{doc}"
        )

    return "\n".join(rows)


def _format_classes(classes):
    if not classes:
        return "- No classes detected."

    rows = []

    for class_info in classes[:12]:
        bases = ", ".join(class_info["bases"]) or "object"
        rows.append(
            f"- {class_info['name']}({bases}) at line {class_info['line']}"
        )

        for method in class_info["methods"][:6]:
            rows.append(
                f"  - method {method['name']}({method['args']}) at line {method['line']}"
            )

    return "\n".join(rows)


def _likely_change_areas(analysis):
    areas = []

    if analysis["routes"]:
        areas.append("API route behavior")

    if "File uploads" in analysis["technologies"]:
        areas.append("File upload handling")

    if "Gemini API" in analysis["technologies"]:
        areas.append("AI generation service")

    if "JSON storage" in analysis["technologies"]:
        areas.append("Local JSON persistence")

    if analysis["classes"]:
        areas.append("Object model or service structure")

    return areas


def _summarize_lines(text, empty="No pull request notes were provided."):
    lines = _clean_lines(text)

    if not lines:
        return empty

    return "\n".join(f"- {line}" for line in lines[:8])


def _clean_lines(text):
    return [
        line.strip()
        for line in (text or "").splitlines()
        if line.strip()
    ]


def _bullet_list(items, empty):
    cleaned = [str(item) for item in items if str(item).strip()]

    if not cleaned:
        return f"- {empty}"

    return "\n".join(f"- {item}" for item in cleaned)
