"""Google Workspace access via keyless domain-wide delegation.

Per-call credentials are minted by :func:`auth.delegated_credentials`, which
impersonates the configured service account (no key file) and acts as the target
Workspace user. Only what the signature feature needs is implemented here.
"""
import logging

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from auth import delegated_credentials
from config import Config

log = logging.getLogger(__name__)

# Scopes minted per operation (must be authorized for the SA's DWD in the
# Admin Console).
GMAIL_SCOPES = [
    "https://www.googleapis.com/auth/gmail.settings.basic",
    "https://www.googleapis.com/auth/gmail.settings.sharing",
]
DIRECTORY_SCOPES = ["https://www.googleapis.com/auth/admin.directory.user.readonly"]


def directory_service():
    creds = delegated_credentials(Config.GOOGLE_ADMIN_EMAIL, DIRECTORY_SCOPES)
    return build("admin", "directory_v1", credentials=creds, cache_discovery=False)


def gmail_service(user_email: str):
    creds = delegated_credentials(user_email, GMAIL_SCOPES)
    return build("gmail", "v1", credentials=creds, cache_discovery=False)


def search_users(query: str) -> list[dict]:
    if not query or len(query) < 2:
        return []
    svc = directory_service()
    results: dict[str, dict] = {}

    if "@" in query:
        queries = [f"email:{query}*"]
    else:
        # Search both given name and family name; merge and deduplicate
        queries = [f"givenName:{query}*", f"familyName:{query}*"]

    for q in queries:
        try:
            page = svc.users().list(
                domain=Config.GOOGLE_DOMAIN,
                query=q,
                projection="basic",
                maxResults=15,
                orderBy="email",
            ).execute()
            for u in page.get("users", []):
                results[u["primaryEmail"]] = u
        except HttpError as e:
            log.error("User search failed for query '%s': %s", q, e)

    return sorted(results.values(), key=lambda u: u.get("primaryEmail", ""))[:20]


def get_user(email: str) -> dict | None:
    try:
        svc = directory_service()
        return svc.users().get(userKey=email, projection="full").execute()
    except HttpError as e:
        if e.resp.status == 404:
            return None
        log.error("get_user failed for %s: %s", email, e)
        return None


def list_all_active_users() -> list[dict]:
    """Fetch all non-suspended users, optionally filtered to one OU subtree.

    With Config.STAFF_OU_PATH blank (the default), every non-suspended user is
    returned — suitable for a small tenant with no /Staff OU.
    """
    users = []
    page_token = None
    svc = directory_service()
    ou_filter = Config.STAFF_OU_PATH
    while True:
        result = svc.users().list(
            domain=Config.GOOGLE_DOMAIN,
            query="isSuspended=false",
            projection="full",
            maxResults=500,
            pageToken=page_token,
            orderBy="email",
        ).execute()
        for u in result.get("users", []):
            if not ou_filter or u.get("orgUnitPath", "").startswith(ou_filter):
                users.append(u)
        page_token = result.get("nextPageToken")
        if not page_token:
            break
    return users
