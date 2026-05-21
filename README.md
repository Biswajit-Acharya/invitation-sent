<<<<<<< HEAD
# Invitation PDF Automation

Django app that reads candidate names from Excel, filters rows by College/Status, registers valid candidates on an existing Netlify website, downloads the Netlify-generated PDFs, and saves them with local serial filenames.

Django does not generate CASL registration IDs and does not create PDFs. The Netlify website remains responsible for registration ID generation and PDF generation.

## Project Structure

```text
student_registration/
  settings.py
  urls.py
  asgi.py
  wsgi.py
registration/
  automation.py
  admin.py
  apps.py
  forms.py
  models.py
  urls.py
  views.py
  migrations/
templates/
  registration/
    base.html
    dashboard.html
    job_detail.html
static/
  registration/
    styles.css
media/
  uploads/
requirements.txt
manage.py
```

## Setup Commands

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m playwright install chromium
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open:

```text
http://127.0.0.1:8000/
```

## App Inputs

- Netlify website URL
- Excel file, saved in `media/uploads`
- Start Excel row, default `101`
- End Excel row, default `200`
- PDF filename start number, for example `5105`
- Output folder path/name

If the output folder is an absolute path, PDFs are saved there. If it is only a folder name, it is created relative to the project folder.

## Excel Columns

The app uses only the `Name` column for Netlify registration.

It also reads these optional columns if present:

- `College`
- `Status`

Header matching is normalized, so `Student Name` becomes `student_name` and `College Name` becomes `college_name`.

## Skip Rules

Rows are skipped if college contains:

- Gandhi Engineering College
- GEC
- Nalanda College
- Nalanda Institute of Technology
- NIT
- Einstein College

Rows are skipped if status contains:

- DC
- NI
- GI
- NIT
- OS
- GEC

Skipped rows do not click Register Candidate, do not trigger CASL ID generation, do not download PDFs, and do not consume filename numbers.

## PDF Naming

If PDF Filename Start Number is `101`:

```text
Puspanjali_Sahu_101.pdf
Suryasnata_Parhi_102.pdf
```

Only successful downloads consume a number.

## Netlify CSS Selectors

Before running against the real website, edit [registration/automation.py](registration/automation.py):

```python
NETLIFY_NAME_INPUT_SELECTOR = "input[name='name']"
REGISTER_BUTTON_SELECTOR = "button:has-text('Register Candidate')"
DOWNLOAD_PDF_BUTTON_SELECTOR = "button:has-text('Download PDF')"
SUCCESS_MESSAGE_SELECTOR = ".success, [role='status']"
```

The browser runs in visible mode first:

```python
browser = playwright.chromium.launch(headless=False)
```

Later, you can change it to `headless=True`.

This app does not bypass CAPTCHA, OTP, login, or website security restrictions.
=======
# invitation-sent
>>>>>>> e5cc3fdf77f9ac099e38252a47846b8d40130e2b
