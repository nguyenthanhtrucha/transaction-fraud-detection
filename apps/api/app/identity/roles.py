"""Canonical role vocabulary shared by the API and the console frontend.

The database and JWT use the codes ANALYST / COMPLIANCE_OFFICER / ADMIN.
The frontend routes are keyed by the shorter slugs analyst / compliance / admin.
Keep the mapping in one place so both sides stay in sync.
"""

ROLE_CODES = ("ANALYST", "COMPLIANCE_OFFICER", "ADMIN")

ROLE_KEY = {
    "ANALYST": "analyst",
    "COMPLIANCE_OFFICER": "compliance",
    "ADMIN": "admin",
}

KEY_TO_ROLE = {key: code for code, key in ROLE_KEY.items()}

# Human-facing label (English is kept deliberately for role names).
ROLE_LABEL = {
    "ANALYST": "Analyst",
    "COMPLIANCE_OFFICER": "Compliance Officer",
    "ADMIN": "Administrator",
}

# Home screen slug per role, mirrored by the frontend navigation config.
ROLE_HOME = {
    "ANALYST": "dashboard",
    "COMPLIANCE_OFFICER": "overview",
    "ADMIN": "overview",
}


def normalize_role(value: str | None) -> str | None:
    """Accept a code or a slug (or the legacy label ADMINISTRATOR) → canonical code."""
    if not value:
        return None
    upper = value.strip().upper()
    if upper in ROLE_CODES:
        return upper
    if upper == "ADMINISTRATOR":
        return "ADMIN"
    return KEY_TO_ROLE.get(value.strip().lower())


def role_key(code: str) -> str:
    return ROLE_KEY.get(code, "analyst")
