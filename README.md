# hidden-gem-fashion-hub
Hidden Gem Fashion Hub Clothing catalogue and WhatsApp odering
# Hidden Gem Fashion Hub

A Flask + SQLite fashion catalogue with WhatsApp ordering, admin product uploads, weekly featured-admin uploads and a basic customer loyalty-points ledger.

## Requirements
- Python 3.10+
- Git
- VS Code (recommended)

## Run on Windows (PowerShell or VS Code terminal)

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
py app.py
```

Open http://127.0.0.1:5000

If PowerShell blocks activation, use Command Prompt:
```cmd
.venv\Scripts\activate.bat
pip install -r requirements.txt
py app.py
```

## Admin login
- Username/phone: `ADMIN`
- Initial password: `ChangeMe123!`

Change this immediately before using the site. For a local demo, set `ADMIN_PASSWORD` before the first run. The initial admin account is created when the database is first created; changing the environment variable later does not change an existing password.

## Customer accounts and loyalty points
Customers register with a name, phone number and password. They can sign in to see their points and point history. The current proposed rule is **1 point for every KSh 100** on an order. An admin must confirm a pending order before points are awarded. Only orders linked to a signed-in customer can automatically receive points; guest orders can still be confirmed but do not receive points. This is a starter loyalty scheme and can be adjusted after the business approves its reward value and terms.

## Weekly image updates
Sign in to `/login`, then open `/admin`.
- Add products and upload their photographs.
- Add the new Admin of the Week and upload their photograph.
- Each new featured admin automatically replaces the previous active feature on the homepage. Older records remain in the database.
- You do not need to rename images manually. The application stores each uploaded image under a unique filename in `static/uploads/`.

The four homepage category cards work before product photographs are available. Add products through the dashboard as stock arrives.

## WhatsApp
The three supplied business numbers are configured in `app.py`. The product order form currently opens a WhatsApp message to the first number (primary contact). The other numbers and the supplied group invitation are available in the site header/footer. Edit `WHATSAPP_NUMBERS` or `WHATSAPP_GROUP` in `app.py` if business contacts change.

## Before public deployment
1. Replace the default admin password and `SECRET_KEY`.
2. Set `debug=False` (the app defaults to this).
3. Use HTTPS and a production WSGI server such as Waitress or Gunicorn.
4. Back up the SQLite database and uploaded images.
5. Confirm the loyalty points value, redemption rules, delivery coverage, returns policy and privacy notice with the business.
6. Use a persistent disk for `hidden_gem.db` and uploaded images. Ephemeral hosting storage can erase them on redeploy.
7. Add CSRF protection, rate limiting, email/SMS verification and stronger account recovery before handling real customer accounts.

## GitHub

```bash
git init
git add .
git commit -m "Initial Hidden Gem Fashion Hub website"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/hidden-gem-fashion-hub.git
git push -u origin main
```

Do not commit `.env`, passwords, customer data, `hidden_gem.db`, or private uploads. The `.gitignore` excludes the database and environment files.
