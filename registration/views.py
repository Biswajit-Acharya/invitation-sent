import threading
from io import BytesIO
from pathlib import Path

from django.contrib import messages
from django.db import close_old_connections
from django.http import FileResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .automation import mark_sent_pdf_remarks, run_registration_job
from .forms import RegistrationJobForm, SentPdfRemarkForm
from .models import RegistrationJob


def dashboard(request):
    sent_pdf_form = SentPdfRemarkForm()
    if request.method == "POST" and request.POST.get("form_name") == "registration_job":
        form = RegistrationJobForm(request.POST, request.FILES)
        if form.is_valid():
            job = form.save(commit=False)
            job.current_filename_number = job.pdf_filename_start_number
            job.job_status = RegistrationJob.STATUS_PENDING
            job.save()

            start_job_in_background(job.id)
            messages.success(request, "Automation started. Live progress will update on this page.")
            return redirect("registration:job_detail", job_id=job.id)
    elif request.method == "POST" and request.POST.get("form_name") == "sent_pdf_remarks":
        form = RegistrationJobForm()
        sent_pdf_form = SentPdfRemarkForm(request.POST, request.FILES)
        if sent_pdf_form.is_valid():
            try:
                updated_excel = build_sent_pdf_remark_response(sent_pdf_form.cleaned_data)
                return updated_excel
            except Exception as exc:
                messages.error(request, str(exc))
    else:
        form = RegistrationJobForm()

    jobs = RegistrationJob.objects.all()[:10]
    return render(
        request,
        "registration/dashboard.html",
        {"form": form, "sent_pdf_form": sent_pdf_form, "jobs": jobs},
    )


def build_sent_pdf_remark_response(cleaned_data):
    excel_file = cleaned_data["excel_file"]
    workbook, checked_count, marked_count = mark_sent_pdf_remarks(
        excel_file=excel_file,
        pdf_folder=cleaned_data["pdf_folder"],
        start_row=cleaned_data.get("start_row"),
        end_row=cleaned_data.get("end_row"),
    )

    output = BytesIO()
    workbook.save(output)
    output.seek(0)

    original_name = Path(excel_file.name).stem
    extension = Path(excel_file.name).suffix or ".xlsx"
    download_name = f"{original_name}_pdf_sent_marked{extension}"
    response = FileResponse(
        output,
        as_attachment=True,
        filename=download_name,
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["X-Checked-Rows"] = str(checked_count)
    response["X-Marked-Rows"] = str(marked_count)
    return response


def start_job_in_background(job_id: int) -> None:
    def worker():
        close_old_connections()
        try:
            job = RegistrationJob.objects.get(id=job_id)
            run_registration_job(job)
        except Exception as exc:
            RegistrationJob.objects.filter(id=job_id).update(
                job_status=RegistrationJob.STATUS_FAILED,
                final_error=str(exc),
            )
        finally:
            close_old_connections()

    thread = threading.Thread(target=worker, daemon=False)
    thread.start()


def job_detail(request, job_id):
    job = get_object_or_404(RegistrationJob, id=job_id)
    results = job.results.all()
    return render(
        request,
        "registration/job_detail.html",
        {"job": job, "results": results},
    )


def job_progress(request, job_id):
    job = get_object_or_404(RegistrationJob, id=job_id)
    processed_rows = job.skipped_rows + job.completed_rows + job.failed_rows
    percent_complete = 0
    if job.total_checked_rows:
        percent_complete = round((processed_rows / job.total_checked_rows) * 100, 1)

    results = [
        {
            "excel_row_number": result.excel_row_number,
            "student_name": result.student_name or "-",
            "college": result.college or "-",
            "status": result.status or "-",
            "result_status": result.result_status,
            "result_label": result.get_result_status_display(),
            "saved_pdf_filename": result.saved_pdf_filename or "-",
            "error_message": result.error_message or "-",
        }
        for result in job.results.order_by("excel_row_number", "id")
    ]

    return JsonResponse(
        {
            "job_status": job.job_status,
            "job_status_label": job.get_job_status_display(),
            "total_checked_rows": job.total_checked_rows,
            "skipped_rows": job.skipped_rows,
            "completed_rows": job.completed_rows,
            "failed_rows": job.failed_rows,
            "downloaded_pdf_count": job.downloaded_pdf_count,
            "current_processing_row": job.current_processing_row or "-",
            "current_filename_number": job.current_filename_number,
            "processed_rows": processed_rows,
            "percent_complete": percent_complete,
            "final_error": job.final_error,
            "is_finished": job.job_status
            in {
                RegistrationJob.STATUS_COMPLETED,
                RegistrationJob.STATUS_STOPPED,
                RegistrationJob.STATUS_FAILED,
            },
            "results": results,
        }
    )


@require_POST
def stop_job(request, job_id):
    job = get_object_or_404(RegistrationJob, id=job_id)
    if job.job_status in {RegistrationJob.STATUS_PENDING, RegistrationJob.STATUS_RUNNING}:
        job.stop_requested = True
        job.job_status = RegistrationJob.STATUS_STOPPING
        job.save(update_fields=["stop_requested", "job_status", "updated_at"])
    return JsonResponse({"ok": True, "job_status": job.job_status})
