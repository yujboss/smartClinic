# Ibrohim Hoji Poliklinikasi CRM (Django + PostgreSQL + Docker)

Staff-friendly clinic CRM with Uzbek UI.

## Main features
- Patients: registration, demographics, contact info (incl. `Passport ID`, optional `Otasining ismi`)
- Visits/arrival tracking: queue status, assigned doctor, prescriptions, payments & debt
- Medical records (EHR): diagnoses, treatment plan, doctor notes
- Appointments: scheduling and patient history
- Staff roles: Admin / Receptionist / Doctor

## Key pages
- Public: `/` (dashboard)
- Login: `/login/`
- Patients: `/patients/`, `/patients/new/`, `/patients/<id>/`
- Visits: `/visits/new/`
- Appointments: `/appointments/new/`
- Medical records: `/records/new/`
- Admin: `/admin/`

## Quick start
1. Copy env:
   ```bash
   cp .env.example .env
   ```
2. (LAN access) In `.env` update `ALLOWED_HOSTS` with your local IP.
3. Start services:
   ```bash
   docker compose up --build
   ```
4. Admin user:
   - Manual:
     ```bash
     docker compose exec web python manage.py createsuperuser
     ```
   - Or auto-create on startup via `.env`:
     ```env
     DJANGO_SUPERUSER_USERNAME=admin
     DJANGO_SUPERUSER_PASSWORD=change_me_strong_password
     DJANGO_SUPERUSER_EMAIL=admin@example.com
     ```

> Note: migrations are applied and static files are collected automatically in `entrypoint.sh`.

If you get Docker “context/symlink” issues on Windows (e.g. OneDrive/Dropbox), move the project to a local non-synced folder (example `C:\dev\KLINIK`).

## Uzbek localization (i18n)
1. Edit: `locale/uz/LC_MESSAGES/django.po`
2. Compile:
   ```bash
   docker compose run --rm --entrypoint /bin/sh web -c "python manage.py compilemessages"
   ```
3. Restart:
   ```bash
   docker compose up --build --force-recreate
   ```

## Telegram notifications (optional)
If configured, messages are sent for:
- new patient added
- new visit added

Add to `.env`:
```env
TELEGRAM_BOT_TOKEN=123456:your_bot_token
TELEGRAM_CHAT_ID=123456789
```

## Backup database (PostgreSQL)
PowerShell (creates `backup_YYYYMMDD_HHMMSS.sql` in the project folder):
```powershell
$ts=Get-Date -Format 'yyyyMMdd_HHmmss'
docker compose exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB"' > "backup_$ts.sql"
```

## Push to GitHub (`yujboss/smartClinic`)
If the repo is empty:
```bash
git init
git add .
git commit -m "Initial Django clinic CRM"
git branch -M main
git remote add origin https://github.com/yujboss/smartClinic.git
git push -u origin main
```

If git is already initialized:
```bash
git add .
git commit -m "Update: clinic features + Uzbek UI"
git remote set-url origin https://github.com/yujboss/smartClinic.git
git push -u origin main
```

