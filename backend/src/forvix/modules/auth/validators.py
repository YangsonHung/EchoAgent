from forvix.core.security import password_issues


def validate_password_or_raise(password: str) -> None:
    issues = password_issues(password)
    if issues:
        raise ValueError(" ".join(issues))
