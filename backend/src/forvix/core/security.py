import re


def password_issues(password: str) -> list[str]:
    issues: list[str] = []

    if len(password) < 8:
        issues.append("Password must be at least 8 characters long.")
    if re.search(r"[A-Z]", password) is None:
        issues.append("Password must contain at least one uppercase letter.")
    if re.search(r"[a-z]", password) is None:
        issues.append("Password must contain at least one lowercase letter.")
    if re.search(r"[0-9]", password) is None:
        issues.append("Password must contain at least one digit.")

    return issues
