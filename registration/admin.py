from django.contrib import admin

from .models import RegistrationJob, StudentRegistrationResult


class StudentRegistrationResultInline(admin.TabularInline):
    model = StudentRegistrationResult
    extra = 0
    readonly_fields = (
        "excel_row_number",
        "student_name",
        "college",
        "status",
        "result_status",
        "saved_pdf_filename",
        "saved_pdf_path",
        "error_message",
    )


@admin.register(RegistrationJob)
class RegistrationJobAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "netlify_url",
        "start_row",
        "end_row",
        "pdf_filename_start_number",
        "pdf_filename_end_number",
        "current_filename_number",
        "current_processing_row",
        "apply_skip_rules",
        "total_checked_rows",
        "completed_rows",
        "failed_rows",
        "skipped_rows",
        "created_at",
    )
    readonly_fields = ("created_at", "updated_at")
    inlines = [StudentRegistrationResultInline]


@admin.register(StudentRegistrationResult)
class StudentRegistrationResultAdmin(admin.ModelAdmin):
    list_display = (
        "student_name",
        "college",
        "status",
        "result_status",
        "saved_pdf_filename",
        "job",
    )
    list_filter = ("result_status", "status", "college")
    search_fields = ("student_name", "college", "registration_number")
