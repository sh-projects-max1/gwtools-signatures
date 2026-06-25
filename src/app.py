import logging

from flask import Flask, flash, redirect, render_template, request, url_for

from appdir import resource_path
from config import Config
from google_client import get_user, list_all_active_users, search_users
from models import (
    create_template,
    delete_template,
    get_active_template,
    get_template,
    init_db,
    list_templates,
    set_active,
    update_template,
)
from signatures import get_signature
from signatures import render_template as render_sig_template
from signatures import set_signature

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger(__name__)

app = Flask(__name__, template_folder=resource_path("templates"))
app.secret_key = Config.SECRET_KEY

# Initialise the SQLite schema on startup (idempotent).
try:
    init_db()
except Exception as _e:
    log.error("DB init failed on startup: %s", _e)


def _actor() -> str:
    """Audit label for log lines. Runs locally, so there's no IAP identity."""
    return "local"


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------

@app.route("/health")
def health():
    return "ok", 200


# ---------------------------------------------------------------------------
# User search
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/search")
def search():
    q = request.args.get("q", "").strip()
    users = search_users(q) if q else []
    return render_template("_search_results.html", users=users, query=q)


# ---------------------------------------------------------------------------
# Signatures
# ---------------------------------------------------------------------------

@app.route("/user/<email>/signature")
def signature_page(email):
    user = get_user(email)
    if not user:
        flash(f"User {email} not found.", "danger")
        return redirect(url_for("index"))
    current_sig = get_signature(email)
    active_template = get_active_template()
    preview_sig = render_sig_template(active_template.html_body, user) if active_template else None
    return render_template(
        "signatures.html",
        user=user,
        current_sig=current_sig,
        active_template=active_template,
        preview_sig=preview_sig,
    )


@app.route("/user/<email>/signature/apply", methods=["POST"])
def signature_apply(email):
    user = get_user(email)
    if not user:
        flash(f"User {email} not found.", "danger")
        return redirect(url_for("index"))
    active_template = get_active_template()
    if not active_template:
        flash("No active template set. Go to Templates to set one.", "warning")
        return redirect(url_for("signature_page", email=email))
    rendered = render_sig_template(active_template.html_body, user)
    ok, msg = set_signature(email, rendered)
    flash(msg, "success" if ok else "danger")
    log.info("[%s] apply_signature %s with template '%s'", _actor(), email, active_template.name)
    return redirect(url_for("signature_page", email=email))


# ---------------------------------------------------------------------------
# Signature templates
# ---------------------------------------------------------------------------

@app.route("/templates")
def templates_page():
    return render_template("templates.html", templates=list_templates())


@app.route("/templates/new", methods=["GET"])
def template_new():
    return render_template("template_editor.html", template=None)


@app.route("/templates/new", methods=["POST"])
def template_create():
    name = request.form.get("name", "").strip()
    html_body = request.form.get("html_body", "").strip()
    if not name or not html_body:
        flash("Name and content are required.", "danger")
        return render_template("template_editor.html", template=None)
    tmpl = create_template(name, html_body)
    flash(f"Template '{tmpl.name}' created.", "success")
    log.info("[%s] create_template '%s' (id=%d)", _actor(), tmpl.name, tmpl.id)
    return redirect(url_for("templates_page"))


@app.route("/templates/<int:template_id>/edit", methods=["GET"])
def template_edit(template_id):
    tmpl = get_template(template_id)
    if not tmpl:
        flash("Template not found.", "danger")
        return redirect(url_for("templates_page"))
    return render_template("template_editor.html", template=tmpl)


@app.route("/templates/<int:template_id>/edit", methods=["POST"])
def template_update(template_id):
    tmpl = get_template(template_id)
    if not tmpl:
        flash("Template not found.", "danger")
        return redirect(url_for("templates_page"))
    name = request.form.get("name", "").strip()
    html_body = request.form.get("html_body", "").strip()
    if not name or not html_body:
        flash("Name and content are required.", "danger")
        return render_template("template_editor.html", template=tmpl)
    update_template(template_id, name, html_body)
    flash(f"Template '{name}' updated.", "success")
    log.info("[%s] update_template id=%d", _actor(), template_id)
    return redirect(url_for("templates_page"))


@app.route("/templates/<int:template_id>/activate", methods=["POST"])
def template_activate(template_id):
    tmpl = get_template(template_id)
    if not tmpl:
        flash("Template not found.", "danger")
        return redirect(url_for("templates_page"))
    set_active(template_id)
    flash(f"Template '{tmpl.name}' is now the active template.", "success")
    log.info("[%s] activate_template id=%d '%s'", _actor(), template_id, tmpl.name)
    return redirect(url_for("templates_page"))


@app.route("/templates/<int:template_id>/delete", methods=["POST"])
def template_delete(template_id):
    tmpl = get_template(template_id)
    if not tmpl:
        flash("Template not found.", "danger")
        return redirect(url_for("templates_page"))
    delete_template(template_id)
    flash(f"Template '{tmpl.name}' deleted.", "success")
    log.info("[%s] delete_template id=%d '%s'", _actor(), template_id, tmpl.name)
    return redirect(url_for("templates_page"))


@app.route("/templates/<int:template_id>/apply-all", methods=["POST"])
def template_apply_all(template_id):
    """Apply one template to every active user (the on-demand replacement for
    the GKE app's nightly CronJob)."""
    tmpl = get_template(template_id)
    if not tmpl:
        flash("Template not found.", "danger")
        return redirect(url_for("templates_page"))

    users = list_all_active_users()
    success = failed = 0
    failures = []
    for user in users:
        email = user.get("primaryEmail", "")
        rendered = render_sig_template(tmpl.html_body, user)
        ok, msg = set_signature(email, rendered)
        if ok:
            success += 1
        else:
            failed += 1
            failures.append(email)
            log.warning("apply-all failed for %s: %s", email, msg)

    if failed == 0:
        flash(f"Applied '{tmpl.name}' to all {success} user(s).", "success")
    else:
        flash(
            f"Applied '{tmpl.name}' to {success} user(s); {failed} failed "
            f"({', '.join(failures)}).",
            "warning",
        )
    log.info("[%s] apply_all template '%s': success=%d failed=%d",
             _actor(), tmpl.name, success, failed)
    return redirect(url_for("templates_page"))


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
