# GW Tools — Portable Signature Manager

A self-contained Windows tool for managing Gmail signatures in a single Google
Workspace tenant. It's a stripped-down, portable repackaging of the signature
feature from the GKE `gwtools` app — **signatures only**, no delegation,
offboarding, database server, IAP, or scheduled jobs.

You run it on demand: double-click the `.exe`, sign in once with a Google admin
account, then edit a template and apply it to one user or everyone.

**Authentication is keyless.** There is no service-account key file to download or
protect (which also sidesteps the `iam.managed.disableServiceAccountKeyCreation`
org policy). Instead the operator signs in with their Google account, and the
tool impersonates the service account to act on users' mailboxes via the
service account's domain-wide delegation.

Everything lives in **one folder**:

```
<your folder>/
  gwtools-signatures.exe     the tool
  config.json                tenant + service-account settings (you provide)
  oauth_client.json          the OAuth client (Desktop) JSON (you provide)
  token.json                 cached sign-in (created automatically after first login)
  gwtools.db                 your templates (created automatically on first run)
```

---

## One-time Google setup (per tenant)

Do this in the **target tenant's own Google account** — this is what keeps it
separate from any other tenant. You'll need a GCP project and Workspace admin.

### 1. Create the project and enable APIs
In **https://console.cloud.google.com** (signed in as the tenant's admin):
- Create a project (e.g. `signature-tool`).
- **APIs & Services → Library** → enable each of:
  - **Admin SDK API**
  - **Gmail API**
  - **IAM Service Account Credentials API**

### 2. Create the service account (no key needed)
- **APIs & Services → Credentials → + Create credentials → Service account**.
- Name it (e.g. `signature-tool`) → **Done**.
- Open it → **Details** → copy the **Unique ID** (a long number) — you'll use it
  to authorize delegation in step 4. Also note the SA **email**
  (`...@PROJECT_ID.iam.gserviceaccount.com`) for `config.json`.
- Confirm **domain-wide delegation** is enabled on the service account.

### 3. Let the operator impersonate the service account
The person who will sign in to the tool needs permission to act as the SA:
- On the service account → **Permissions** (or *Principals with access*) →
  **Grant access** → add the operator's Google account as principal → role
  **Service Account Token Creator** → **Save**.

### 4. Authorize domain-wide delegation (Admin Console)
In **https://admin.google.com** (as a Super Admin):
- **Security → Access and data control → API controls → Manage Domain Wide
  Delegation → Add new**.
- **Client ID:** the service account's **Unique ID** from step 2.
- **Scopes** (paste all three, comma-separated):
  ```
  https://www.googleapis.com/auth/gmail.settings.basic,https://www.googleapis.com/auth/gmail.settings.sharing,https://www.googleapis.com/auth/admin.directory.user.readonly
  ```
- **Authorize** (allow a few minutes to propagate).

### 5. Create the OAuth client for sign-in
Back in **console.cloud.google.com**:
- **APIs & Services → OAuth consent screen** → User type **Internal** → fill the
  basic app name/email → Save. (Internal = no Google verification needed.)
- **APIs & Services → Credentials → + Create credentials → OAuth client ID** →
  Application type **Desktop app** → Create.
- **Download JSON** — this is your **`oauth_client.json`**.

---

## Assemble the portable folder

1. Put `gwtools-signatures.exe` in a folder.
2. Put the downloaded OAuth client JSON beside it as **`oauth_client.json`**.
3. Create **`config.json`** (copy `config.example.json`) and fill it in:
   ```json
   {
     "google_domain": "thetenant.com",
     "google_admin_email": "admin@thetenant.com",
     "service_account_email": "signature-tool@PROJECT_ID.iam.gserviceaccount.com",
     "oauth_client_file": "oauth_client.json",
     "staff_ou_path": ""
   }
   ```
   - `google_admin_email` — an admin the tool impersonates to read the directory.
   - `service_account_email` — the SA from step 2.
   - `staff_ou_path` — blank = apply to **all** non-suspended users. Set to an OU
     path (e.g. `/Staff`) to restrict "Apply to all users" to that subtree.

Then double-click `gwtools-signatures.exe`. On first run a browser opens for
Google sign-in (sign in as the operator account from step 3). After that the
login is cached in `token.json` and reused silently.

---

## Using the tool

- **User Search** — find a user; open **Signature** to preview/apply to just them.
- **Signature Templates** — create a template with `{{first_name}}`, `{{job_title}}`,
  `{{email}}`, etc. (variable buttons + live preview in the editor).
  - **Activate** sets the template used on the per-user page.
  - **Apply to all users** pushes that template to every active user's Gmail
    signature now (the on-demand replacement for the cloud app's nightly job).

Supported variables: `first_name`, `last_name`, `full_name`, `job_title`,
`department`, `phone`, `mobile`, `email`, `address`. Conditional blocks use
`IFEXISTS({{var}}, shown_if_present, shown_if_blank)`.

---

## Building the .exe (on a Windows dev machine)

```powershell
cd main/gwtools-signatures-portable
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt pyinstaller
pyinstaller build.spec        # -> dist/gwtools-signatures.exe
```

Copy `dist/gwtools-signatures.exe` into the portable folder described above.

You can also run from source (reads config.json from `src/` in this mode):

```powershell
pip install -r requirements.txt
python src/launcher.py
```

---

## macOS

The code is identical and fully cross-platform; only the executable is per-OS, and
**PyInstaller cannot cross-compile** — a Mac binary must be built on a Mac. The same
`build.spec`, `config.json`, `oauth_client.json` and folder layout apply.

### Option A — build a Mac binary (recommended, gives the same portable folder)

On the Mac (needs Python 3.11+):

```bash
cd gwtools-signatures-portable
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt pyinstaller
pyinstaller build.spec        # -> dist/gwtools-signatures   (a Unix binary, no .exe)
```

Assemble the folder the same way as Windows, but with the Mac binary:

```
your-folder/
  gwtools-signatures       <- from dist/ (chmod +x if needed)
  run.command              <- double-click launcher (chmod +x once)
  config.json
  oauth_client.json
```

Make the launchers executable once: `chmod +x gwtools-signatures run.command`.
Then **double-click `run.command`** (it opens Terminal and starts the tool), or run
`./gwtools-signatures` directly.

### Option B — run from source (no build)

```bash
cd gwtools-signatures-portable
pip install -r requirements.txt
python3 src/launcher.py        # put config.json + oauth_client.json in src/ for this mode
```

### Gatekeeper (first launch)

The binary isn't code-signed/notarised, so macOS will block it the first time
("cannot be opened because the developer cannot be verified"). Either:
- **Right-click → Open** (then confirm), or
- clear the quarantine flag once: `xattr -dr com.apple.quarantine gwtools-signatures run.command`

Everything else — sign-in, templates, apply — works exactly as on Windows.

---

## Security notes

- **No service-account key** is stored anywhere. The tool authenticates as the
  operator (cached in `token.json`) and impersonates the SA at runtime.
- `token.json` holds the operator's refresh token — treat it like a password.
  Delete it to force a fresh sign-in (e.g. to hand the folder to a different
  operator, who then signs in as themselves).
- `oauth_client.json` is an OAuth *client* (id + secret) for a Desktop app — not
  a user credential, but keep it private as good practice.
- The web UI binds to `127.0.0.1` only — not reachable from the network, no login
  on the web UI itself (only someone on the machine can open it).
- Fully independent of the HTW `gwtools` deployment: own project, own service
  account, own config and database.
```
