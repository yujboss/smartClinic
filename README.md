# Medical Clinic CRM (Django + PostgreSQL + Docker)

This project is a modular staff-facing Clinic CRM to manage:

- Patient registration and demographics
- Patient arrival/queue tracking
- Doctor assignment and prescriptions
- Payment method (cash/card/unpaid) and debt tracking
- Medical records (EHR-style notes/history)
- Appointment scheduling
- Role-aware staff accounts (Admin/Receptionist/Doctor)

## Architecture (Phase 1)

The project is split into focused Django apps:

- `accounts`: custom staff user and role management
- `patients`: patient demographic and contact information
- `visits`: check-in workflow, queue status, consultation, payment, debt, prescriptions
- `records`: structured medical record entries tied to patients and optionally visits
- `appointments`: future booking and calendar-ready scheduling

### Data Flow

1. Receptionist creates/updates a `Patient`.
2. On arrival, staff creates a `Visit`, assigns a doctor, and updates `queue_status`.
3. Doctor adds diagnosis/notes and prescription items for the visit.
4. Billing fields on `Visit` calculate debt automatically based on paid amount.
5. Doctor creates a `MedicalRecord` (optionally linked one-to-one with `Visit`) for longitudinal history.
6. Staff schedules follow-up through `Appointment`.

This separation keeps domain boundaries clear while enabling future REST APIs and patient portal support.

## Core Models (Phase 2)

Model code is implemented in:

- `clinic_crm/accounts/models.py`
- `clinic_crm/patients/models.py`
- `clinic_crm/visits/models.py`
- `clinic_crm/records/models.py`
- `clinic_crm/appointments/models.py`

Key relationships:

- `Patient 1..* Visit`
- `Patient 1..* Appointment`
- `Patient 1..* MedicalRecord`
- `Doctor(StaffUser) 1..* Visit`
- `Doctor(StaffUser) 1..* Appointment`
- `Visit 1..* PrescriptionItem`
- `Visit 0..1 MedicalRecord`

## Docker Setup (Phase 3)

Files included:

- `Dockerfile`
- `docker-compose.yml`
- `entrypoint.sh`
- `.env.example`

### Run the project

1. Copy environment file:

   ```bash
   cp .env.example .env
   ```

2. Build and start services:

   ```bash
   docker compose up --build
   ```

If you are on Windows and the project is inside Dropbox/OneDrive and you get:
`unable to evaluate symlinks in context path` or `There are no more files`, move/copy the project to a local non-synced folder (example `C:\dev\KLINIK`) and run Docker there.

3. Create a superuser:

   ```bash
   docker compose exec web python manage.py createsuperuser
   ```

4. Open:
   - App: [http://localhost:8000](http://localhost:8000)
   - Admin: [http://localhost:8000/admin](http://localhost:8000/admin)

> Note: migrations are applied automatically in `entrypoint.sh`.

## Uzbek Localization (i18n)

Localization is enabled with Django i18n and Uzbek (`uz`) is the default language.

### Files used for translation

- `locale/uz/LC_MESSAGES/django.po` (translation source)
- `locale/uz/LC_MESSAGES/django.mo` (compiled translation file)

### Apply Uzbek translations

1. Edit translation text in:

   ```bash
   locale/uz/LC_MESSAGES/django.po
   ```

2. Compile translations:

   ```bash
   docker compose run --rm --entrypoint /bin/sh web -c "python manage.py compilemessages"
   ```

3. Restart services:

   ```bash
   docker compose up --build
   ```

If UI is still not updated, recreate containers:

```bash
docker compose down
docker compose up --build --force-recreate
```

## Frontend Strategy (Phase 4)

A simple staff dashboard template is provided:

- `templates/base.html`
- `templates/patients/dashboard.html`

This keeps UX minimal and fast to iterate with Django Templates. You can progressively add HTMX for inline queue updates and appointment actions without moving to a heavy SPA.

## Git Initialization

If you want to start versioning immediately:

```bash
git init
git add .
git commit -m "Initial modular Django clinic CRM scaffold"
```

## Push to GitHub (`yujboss/smartClinic`)

If the remote repo is empty, initialize and push with:

```bash
git init
git add .
git commit -m "Initial Django clinic CRM with Docker and Uzbek i18n"
git branch -M main
git remote add origin https://github.com/yujboss/smartClinic.git
git push -u origin main
```

If git is already initialized:

```bash
git add .
git commit -m "Add Uzbek localization and Docker fixes"
git remote set-url origin https://github.com/yujboss/smartClinic.git
git push -u origin main
```

## Next Suggested Enhancements

- Add Django REST Framework API (`/api/v1/`) for future patient portal
- Add audit logs for clinical/compliance actions
- Add soft-delete and archival policies
- Add role-based permission decorators for staff views
- Add tests for model business rules (especially debt and queue transitions)
