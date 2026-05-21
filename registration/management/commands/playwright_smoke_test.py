import tempfile
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from django.core.management.base import BaseCommand
from django.core.files import File
from django.db import close_old_connections
from openpyxl import Workbook

from registration.automation import run_registration_job
from registration.models import RegistrationJob


class Command(BaseCommand):
    help = "Runs a local smoke test for Excel reading, Playwright threading, PDF download, and filename numbering."

    def handle(self, *args, **options):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            site_dir = temp_path / "site"
            site_dir.mkdir()
            output_dir = temp_path / "pdfs"

            (site_dir / "index.html").write_text(TEST_HTML, encoding="utf-8")
            (site_dir / "invitation.pdf").write_bytes(b"%PDF-1.4\n% Smoke test PDF\n")

            workbook = Workbook()
            sheet = workbook.active
            sheet.append(["Name", "College", "Status"])
            sheet.append(["Valid Student", "Other College", "OK"])
            sheet.append(["Skipped Student", "GEC", "OK"])
            excel_path = temp_path / "students.xlsx"
            workbook.save(excel_path)

            server = ThreadingHTTPServer(("127.0.0.1", 0), SimpleHTTPRequestHandler)
            port = server.server_address[1]
            server_thread = threading.Thread(
                target=serve_directory,
                args=(server, site_dir),
                daemon=True,
            )
            server_thread.start()

            job = RegistrationJob(
                netlify_url=f"http://127.0.0.1:{port}/index.html",
                start_row=2,
                end_row=3,
                pdf_filename_start_number=101,
                current_filename_number=101,
                output_folder=str(output_dir),
            )
            with excel_path.open("rb") as excel_file:
                job.excel_file.save("smoke_students.xlsx", File(excel_file), save=False)
            job.save()

            error = run_in_thread(job.id)
            server.shutdown()

            if error:
                raise error

            job.refresh_from_db()
            if job.completed_rows != 1 or job.skipped_rows != 1 or job.downloaded_pdf_count != 1:
                raise RuntimeError("Smoke test counters did not match expected values.")

            expected_pdf = output_dir / "Valid_Student_101.pdf"
            if not expected_pdf.exists():
                raise RuntimeError(f"Expected PDF was not saved: {expected_pdf}")

            result = job.results.get(result_status="completed")
            if result.error_message:
                raise RuntimeError(result.error_message)

            self.stdout.write(self.style.SUCCESS("Playwright smoke test passed."))


def run_in_thread(job_id):
    result = {"error": None}

    def worker():
        close_old_connections()
        try:
            job = RegistrationJob.objects.get(id=job_id)
            run_registration_job(job)
        except Exception as exc:
            result["error"] = exc
        finally:
            close_old_connections()

    thread = threading.Thread(target=worker, daemon=False)
    thread.start()
    thread.join()
    return result["error"]


def serve_directory(server, directory):
    import os

    old_cwd = os.getcwd()
    os.chdir(directory)
    try:
        server.serve_forever()
    finally:
        os.chdir(old_cwd)


TEST_HTML = """<!doctype html>
<html>
<body>
  <input id="name" placeholder="Candidate Name" />
  <input id="regId" />
  <span id="candidateReg">CASL260001</span>
  <button id="register">Register Candidate</button>
  <p class="success" style="display:none;">Done</p>
  <a id="download" href="/invitation.pdf" download="invitation.pdf">
    <button>Download PDF</button>
  </a>
  <script>
    document.querySelector("#register").addEventListener("click", () => {
      document.querySelector("#candidateReg").textContent = document.querySelector("#regId").value;
      document.querySelector(".success").style.display = "block";
    });
  </script>
</body>
</html>
"""
