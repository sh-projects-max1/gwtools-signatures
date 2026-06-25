import logging
import re

from googleapiclient.errors import HttpError

from google_client import gmail_service

log = logging.getLogger(__name__)

_VAR = re.compile(r"\{\{(\w+)\}\}")

# IFEXISTS({{var1}}{{var2}}, value_if_all_exist, value_if_any_missing)
# Condition is true when ALL {{variable}} references in the first argument are non-empty.
_IFEXISTS = re.compile(r"IFEXISTS\(\s*(.+?)\s*,(.+?),(.*?)\)", re.DOTALL)


def _user_vars(user: dict) -> dict:
    name = user.get("name", {})
    orgs = user.get("organizations", [{}])
    org = orgs[0] if orgs else {}
    phones = user.get("phones", [])
    work_phone = next((p["value"] for p in phones if p.get("type") == "work"), "")
    mobile = next((p["value"] for p in phones if p.get("type") == "mobile"), "")
    addresses = user.get("addresses", [])
    work_address = next(
        (a.get("formatted", "") for a in addresses if a.get("type") == "work"), ""
    )
    first = name.get("givenName", "")
    last = name.get("familyName", "")
    return {
        "first_name": first,
        "last_name": last,
        "full_name": f"{first} {last}".strip(),
        "job_title": org.get("title", ""),
        "department": org.get("department", ""),
        "phone": work_phone,
        "mobile": mobile,
        "email": user.get("primaryEmail", ""),
        "address": work_address,
    }


def render_template(html_body: str, user: dict) -> str:
    vars = _user_vars(user)

    def _resolve_vars(text: str) -> str:
        return _VAR.sub(lambda m: vars.get(m.group(1), ""), text)

    def eval_ifexists(m):
        condition, true_val, false_val = m.group(1), m.group(2), m.group(3)
        var_names = _VAR.findall(condition)
        if var_names and all(vars.get(v, "").strip() for v in var_names):
            return _resolve_vars(true_val)
        return _resolve_vars(false_val)

    result = _IFEXISTS.sub(eval_ifexists, html_body)
    return _VAR.sub(lambda m: vars.get(m.group(1), m.group(0)), result)


def get_signature(user_email: str) -> str:
    try:
        svc = gmail_service(user_email)
        result = svc.users().settings().sendAs().list(userId="me").execute()
        for send_as in result.get("sendAs", []):
            if send_as.get("isPrimary"):
                return send_as.get("signature", "")
        return ""
    except HttpError as e:
        log.error("get_signature failed for %s: %s", user_email, e)
        return ""


def set_signature(user_email: str, html: str) -> tuple[bool, str]:
    try:
        svc = gmail_service(user_email)
        svc.users().settings().sendAs().patch(
            userId="me",
            sendAsEmail=user_email,
            body={"signature": html},
        ).execute()
        return True, "Signature updated."
    except HttpError as e:
        log.error("set_signature failed for %s: %s", user_email, e)
        return False, f"Failed to update signature: {e.reason}"
