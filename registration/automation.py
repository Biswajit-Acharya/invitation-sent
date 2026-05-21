import os
import re
from pathlib import Path

from openpyxl import load_workbook

from .models import RegistrationJob, StudentRegistrationResult


# Change these selectors to match the exact Netlify website.
NETLIFY_NAME_INPUT_SELECTOR = "#name, input[placeholder='Candidate Name']"  # TODO: update Netlify name input selector
NETLIFY_REGISTRATION_ID_INPUT_SELECTOR = "#regId"  # TODO: update Netlify registration ID input selector
REGISTER_BUTTON_SELECTOR = "button:has-text('Register Candidate')"  # TODO: update register button selector
DOWNLOAD_PDF_BUTTON_SELECTOR = "button:has-text('Download PDF')"  # TODO: update download PDF button selector
SUCCESS_MESSAGE_SELECTOR = "#candidateReg"  # TODO: update success/completion selector; current site writes registered ID here

SKIP_COLLEGE_KEYWORDS = [
    "gandhi engineering college",
    "gandhi engg college",
    "gec",
    "nalanda college",
    "nalanda institute",
    "nalanda institute of technology",
    "nalnda institute",
    "nalnda institute of technology",
    "einstein",
    "eienstein",
    "einstein academy",
    "einstein college",
    "eienstein college",
]
SKIP_COLLEGE_ACRONYMS = {"GEC", "NIT"}
SKIP_STATUS_KEYWORDS = ["DC", "NI", "GI", "NIT", "OS", "GEC", "EINSTEIN", "EIENSTEIN"]
SKIP_STATUS_PHRASES = [
    "ALREADY PLACED",
    "PLACED",
    "NOT INTEREST",
    "NOT INTERESTED",
    "OUTSIDE ODISHA",
    "OUT OF ODISHA",
    "OTHER STATE",
    "OUTSIDE STATE",
    "NON ODISHA",
    "PUNE",
    "NUMBER DOES NOT EXIST",
    "NUM NOT EXIST",
    "NOT EXIST",
    "NOT REMEMBER",
    "NOT REMEMBERING",
    "NOT REMMENBERING",
]


def run_registration_job(job: RegistrationJob) -> None:
    # Playwright's sync API owns an internal event loop. This app runs the job in
    # a dedicated worker thread and performs ordinary Django ORM writes for logs.
    os.environ.setdefault("DJANGO_ALLOW_ASYNC_UNSAFE", "true")

    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise RuntimeError(
            "Playwright is not installed. Run `pip install -r requirements.txt` "
            "and `python -m playwright install chromium`."
        ) from exc

    rows = read_excel_rows(job.excel_file.path, job.start_row, job.end_row)
    job.total_checked_rows = len(rows)
    job.current_filename_number = job.pdf_filename_start_number
    job.job_status = RegistrationJob.STATUS_RUNNING
    job.final_error = ""
    job.save(
        update_fields=[
            "total_checked_rows",
            "current_filename_number",
            "job_status",
            "final_error",
            "updated_at",
        ]
    )

    output_dir = build_output_dir(job.output_folder)
    filename_number = job.current_filename_number
    seen_candidate_keys: set[tuple[str, str]] = set()

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=False)
        context = browser.new_context(accept_downloads=True)
        page = context.new_page()

        try:
            for row in rows:
                job.refresh_from_db(fields=["stop_requested", "job_status"])
                if job.stop_requested:
                    job.job_status = RegistrationJob.STATUS_STOPPED
                    job.save(update_fields=["job_status", "updated_at"])
                    break
                if job.pdf_filename_end_number and filename_number > job.pdf_filename_end_number:
                    job.job_status = RegistrationJob.STATUS_COMPLETED
                    job.save(update_fields=["job_status", "updated_at"])
                    break

                job.current_processing_row = row["excel_row_number"]
                job.current_filename_number = filename_number
                job.job_status = RegistrationJob.STATUS_RUNNING
                job.save(
                    update_fields=[
                        "current_processing_row",
                        "current_filename_number",
                        "job_status",
                        "updated_at",
                    ]
                )

                student_name = row.get("name", "")
                gmail = row.get("gmail", "")
                college = row.get("college", "")
                status = row.get("status", "")

                if not student_name:
                    record_result(
                        job=job,
                        excel_row_number=row["excel_row_number"],
                        student_name=student_name,
                        college=college,
                        status=status,
                        result_status=StudentRegistrationResult.RESULT_FAILED,
                        error_message="Name column is empty or missing for this row.",
                    )
                    job.failed_rows += 1
                    job.save(update_fields=["failed_rows", "updated_at"])
                    continue

                candidate_key = normalize_candidate_key(student_name, gmail)
                if candidate_key and candidate_key in seen_candidate_keys:
                    record_result(
                        job=job,
                        excel_row_number=row["excel_row_number"],
                        student_name=student_name,
                        college=college,
                        status=status,
                        result_status=StudentRegistrationResult.RESULT_SKIPPED,
                        error_message="Skipped duplicate candidate with same name and Gmail.",
                    )
                    job.skipped_rows += 1
                    job.save(update_fields=["skipped_rows", "updated_at"])
                    continue

                if candidate_key:
                    seen_candidate_keys.add(candidate_key)

                if job.apply_skip_rules and should_skip(college=college, status=status):
                    record_result(
                        job=job,
                        excel_row_number=row["excel_row_number"],
                        student_name=student_name,
                        college=college,
                        status=status,
                        result_status=StudentRegistrationResult.RESULT_SKIPPED,
                        error_message="Skipped by college or status rule.",
                    )
                    job.skipped_rows += 1
                    job.save(update_fields=["skipped_rows", "updated_at"])
                    continue

                try:
                    pdf_path = process_student_on_netlify(
                        page=page,
                        netlify_url=job.netlify_url,
                        student_name=student_name,
                        output_dir=output_dir,
                        filename_number=filename_number,
                    )
                    record_result(
                        job=job,
                        excel_row_number=row["excel_row_number"],
                        student_name=student_name,
                        college=college,
                        status=status,
                        result_status=StudentRegistrationResult.RESULT_COMPLETED,
                        saved_pdf_path=pdf_path,
                    )
                    filename_number += 1
                    job.completed_rows += 1
                    job.downloaded_pdf_count += 1
                    job.current_filename_number = filename_number
                    job.save(
                        update_fields=[
                            "completed_rows",
                            "downloaded_pdf_count",
                            "current_filename_number",
                            "updated_at",
                        ]
                    )
                except Exception as exc:
                    record_result(
                        job=job,
                        excel_row_number=row["excel_row_number"],
                        student_name=student_name,
                        college=college,
                        status=status,
                        result_status=StudentRegistrationResult.RESULT_FAILED,
                        error_message=str(exc),
                    )
                    job.failed_rows += 1
                    job.save(update_fields=["failed_rows", "updated_at"])

            job.refresh_from_db(fields=["stop_requested", "job_status"])
            if job.job_status != RegistrationJob.STATUS_STOPPED:
                job.job_status = RegistrationJob.STATUS_COMPLETED
                job.save(update_fields=["job_status", "updated_at"])
        finally:
            page.close()
            context.close()
            browser.close()


def read_excel_rows(excel_path: str, start_row: int, end_row: int) -> list[dict[str, str]]:
    workbook = load_workbook(excel_path, data_only=True)
    sheet = workbook.active
    header_map = get_header_map(sheet)

    name_column = find_column(header_map, ["name", "student_name", "candidate_name"])
    gmail_column = find_column(
        header_map,
        [
            "gmail",
            "gmail_id",
            "gmail_address",
            "email",
            "email_id",
            "email_address",
            "mail",
            "mail_id",
        ],
    )
    college_column = find_column(header_map, ["college", "college_name", "institution"])
    status_column = find_column(
        header_map,
        [
            "status",
            "remark_status",
            "remarks_status",
            "application_status",
            "candidate_status",
            "remark",
            "remarks",
        ],
    )

    data_rows = []
    for excel_row_number in range(start_row, end_row + 1):
        if excel_row_number > sheet.max_row:
            break

        data_rows.append(
            {
                "excel_row_number": excel_row_number,
                "name": get_cell_value(sheet, excel_row_number, name_column),
                "gmail": get_cell_value(sheet, excel_row_number, gmail_column),
                "college": get_cell_value(sheet, excel_row_number, college_column),
                "status": get_cell_value(sheet, excel_row_number, status_column),
            }
        )

    return data_rows


def mark_sent_pdf_remarks(
    *,
    excel_file,
    pdf_folder: str,
    start_row: int | None = None,
    end_row: int | None = None,
    tick_value: str = "✓",
):
    excel_name = str(getattr(excel_file, "name", excel_file)).lower()
    workbook = load_workbook(excel_file, keep_vba=excel_name.endswith(".xlsm"))
    sheet = workbook.active
    header_map = get_header_map(sheet)

    name_column = find_column(header_map, ["name", "student_name", "candidate_name"])
    if not name_column:
        raise ValueError("Name column was not found in the Excel file.")

    remark_column = find_column(
        header_map,
        [
            "remark",
            "remarks",
            "sent",
            "pdf_sent",
            "invitation_sent",
            "status",
        ],
    )
    if not remark_column:
        remark_column = sheet.max_column + 1
        sheet.cell(row=1, column=remark_column).value = "Remark"

    sent_pdf_keys = build_sent_pdf_name_keys(pdf_folder)
    if not sent_pdf_keys:
        raise ValueError("No PDF files were found in the selected folder.")

    first_row = start_row or 2
    last_row = min(end_row or sheet.max_row, sheet.max_row)
    checked_count = 0
    marked_count = 0

    for excel_row_number in range(first_row, last_row + 1):
        student_name = get_cell_value(sheet, excel_row_number, name_column)
        if not student_name:
            continue

        checked_count += 1
        if normalize_pdf_match_key(student_name) in sent_pdf_keys:
            sheet.cell(row=excel_row_number, column=remark_column).value = tick_value
            marked_count += 1

    return workbook, checked_count, marked_count


def build_sent_pdf_name_keys(pdf_folder: str) -> set[str]:
    folder = build_existing_folder(pdf_folder)
    sent_pdf_keys = set()
    for pdf_path in folder.glob("*.pdf"):
        name_part = re.sub(r"[_\-\s]*\d+$", "", pdf_path.stem).strip()
        key = normalize_pdf_match_key(name_part)
        if key:
            sent_pdf_keys.add(key)
    return sent_pdf_keys


def build_existing_folder(folder_name_or_path: str) -> Path:
    cleaned_path = folder_name_or_path.strip().strip('"').strip("'")
    folder = Path(cleaned_path).expanduser()
    if not folder.is_absolute():
        folder = Path.cwd() / folder
    if not folder.exists() or not folder.is_dir():
        raise ValueError(f"PDF folder was not found: {folder}")
    return folder


def process_student_on_netlify(
    *,
    page,
    netlify_url: str,
    student_name: str,
    output_dir: Path,
    filename_number: int,
) -> Path:
    from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

    page.goto(netlify_url, wait_until="domcontentloaded", timeout=30000)

    # This tool only enters the candidate name and clicks the site controls.
    # It does not bypass CAPTCHA, OTP, login, or other security restrictions.
    name_input = page.locator(NETLIFY_NAME_INPUT_SELECTOR).first
    name_input.fill(student_name, timeout=10000)

    expected_registration_id = make_casl_registration_id(filename_number)
    registration_id_input = page.locator(NETLIFY_REGISTRATION_ID_INPUT_SELECTOR).first
    registration_id_input.fill(expected_registration_id, timeout=10000)
    page.evaluate(
        """([selector, value]) => {
            const element = document.querySelector(selector);
            if (!element) return;
            element.value = value;
            element.dispatchEvent(new Event('input', { bubbles: true }));
            element.dispatchEvent(new Event('change', { bubbles: true }));
        }""",
        [NETLIFY_REGISTRATION_ID_INPUT_SELECTOR, expected_registration_id],
    )
    actual_registration_id = registration_id_input.input_value(timeout=10000).strip()
    if actual_registration_id != expected_registration_id:
        raise RuntimeError(
            "Registration ID field did not keep the expected value. "
            f"Expected {expected_registration_id}, found {actual_registration_id or 'blank'}."
        )

    page.locator(REGISTER_BUTTON_SELECTOR).click(timeout=10000)
    wait_for_registration_completion(page, expected_registration_id)

    try:
        with page.expect_download(timeout=30000) as download_info:
            page.locator(DOWNLOAD_PDF_BUTTON_SELECTOR).click(timeout=10000)
        download = download_info.value
    except PlaywrightTimeoutError as exc:
        raise RuntimeError(
            "Registration completed, but no PDF download was detected. "
            "Check DOWNLOAD_PDF_BUTTON_SELECTOR and the Netlify page behavior."
        ) from exc

    pdf_path = output_dir / make_pdf_filename(student_name, filename_number)
    download.save_as(str(pdf_path))
    return pdf_path


def get_header_map(sheet) -> dict[str, int]:
    header_map = {}
    for column_number in range(1, sheet.max_column + 1):
        normalized = normalize_header(sheet.cell(row=1, column=column_number).value)
        if normalized:
            header_map[normalized] = column_number
    return header_map


def find_column(header_map: dict[str, int], names: list[str]) -> int | None:
    for name in names:
        if name in header_map:
            return header_map[name]
    return None


def get_cell_value(sheet, row_number: int, column_number: int | None) -> str:
    if not column_number:
        return ""
    value = sheet.cell(row=row_number, column=column_number).value
    return "" if value is None else str(value).strip()


def should_skip(*, college: str, status: str) -> bool:
    normalized_college = " ".join((college or "").lower().split())
    college_tokens = set(re.findall(r"[A-Z0-9]+", str(college or "").upper()))
    normalized_status = normalize_status_value(status)
    college_skip = (
        any(keyword in normalized_college for keyword in SKIP_COLLEGE_KEYWORDS)
        or bool(college_tokens.intersection(SKIP_COLLEGE_ACRONYMS))
    )
    status_tokens = set(normalized_status.split())
    status_skip = (
        normalized_status in SKIP_STATUS_KEYWORDS
        or bool(status_tokens.intersection(SKIP_STATUS_KEYWORDS))
        or any(phrase in normalized_status for phrase in SKIP_STATUS_PHRASES)
        or "EINSTEIN" in normalized_status
        or "EIENSTEIN" in normalized_status
    )
    return college_skip or status_skip


def normalize_header(value) -> str:
    if value is None:
        return ""
    header = str(value).strip().lower()
    header = re.sub(r"[^a-z0-9]+", "_", header)
    return header.strip("_")


def normalize_status_value(value: str) -> str:
    status = str(value or "").strip().upper()
    status = re.sub(r"[^A-Z0-9]+", " ", status)
    status = " ".join(status.split())
    return status


def normalize_candidate_key(name: str, gmail: str) -> tuple[str, str] | None:
    normalized_name = " ".join(str(name or "").strip().lower().split())
    normalized_gmail = str(gmail or "").strip().lower()
    if not normalized_name or not normalized_gmail:
        return None
    return normalized_name, normalized_gmail


def normalize_pdf_match_key(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", str(value or "").lower())


def make_casl_registration_id(filename_number: int) -> str:
    return f"CASL262{filename_number:03d}"


def wait_for_registration_completion(page, expected_registration_id: str) -> None:
    # The current Netlify site advances the editable #regId input after register.
    # The registered ID that goes into the PDF remains visible in #candidateReg.
    page.locator(SUCCESS_MESSAGE_SELECTOR).wait_for(state="visible", timeout=30000)
    page.wait_for_function(
        """([selector, expected]) => {
            const element = document.querySelector(selector);
            if (!element) return false;
            const value = (element.value || element.textContent || '').trim();
            return value === expected;
        }""",
        arg=[SUCCESS_MESSAGE_SELECTOR, expected_registration_id],
        timeout=30000,
    )


def build_output_dir(folder_name_or_path: str) -> Path:
    cleaned_path = folder_name_or_path.strip().strip('"').strip("'")
    output_dir = Path(cleaned_path).expanduser()
    if not output_dir.is_absolute():
        output_dir = Path.cwd() / output_dir
    output_dir.mkdir(parents=True, exist_ok=True)
    return output_dir


def make_pdf_filename(student_name: str, filename_number: int) -> str:
    clean_name = re.sub(r"[^A-Za-z0-9]+", "_", student_name.strip()).strip("_")
    if not clean_name:
        clean_name = "Student"
    return f"{clean_name}_{filename_number}.pdf"


def record_result(
    *,
    job: RegistrationJob,
    excel_row_number: int,
    student_name: str,
    college: str,
    status: str,
    result_status: str,
    saved_pdf_path: Path | None = None,
    error_message: str = "",
) -> StudentRegistrationResult:
    saved_pdf_filename = saved_pdf_path.name if saved_pdf_path else ""
    return StudentRegistrationResult.objects.create(
        job=job,
        excel_row_number=excel_row_number,
        student_name=student_name,
        college=college,
        status=status,
        result_status=result_status,
        saved_pdf_filename=saved_pdf_filename,
        saved_pdf_path=str(saved_pdf_path) if saved_pdf_path else "",
        error_message=error_message,
    )
