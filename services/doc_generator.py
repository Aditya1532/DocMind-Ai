# Build prompt for technical documentation
def build_documentation_prompt(code_content):

    return f"""
    Analyze the following codebase and generate detailed technical documentation.

    Include:
    1. Project overview
    2. Functions and methods
    3. API endpoints
    4. Parameters and return values
    5. Class descriptions
    6. Example usage
    7. Code flow explanation
    8. Best practices used

    Code:
    {code_content}
    """


# Build prompt for README generation
def build_readme_prompt(code_content):

    return f"""
    Generate a professional README.md file for this project.

    Include:
    1. Project title
    2. Project description
    3. Features
    4. Installation guide
    5. Usage instructions
    6. Technologies used
    7. Example commands
    8. Future improvements

    Project Code:
    {code_content}
    """


# Build prompt for PR summary
def build_pr_prompt(pr_text):

    return f"""
    Summarize this pull request professionally.

    Include:
    1. Features added
    2. Bugs fixed
    3. Improvements
    4. Breaking changes
    5. Deployment impact

    Pull Request:
    {pr_text}
    """


# Build prompt for deployment analysis
def build_deployment_prompt(deployment_logs):

    return f"""
    Analyze the following deployment logs.

    Generate:
    1. Deployment summary
    2. Updated services
    3. Version changes
    4. Warnings/errors
    5. Recommendations

    Deployment Logs:
    {deployment_logs}
    """