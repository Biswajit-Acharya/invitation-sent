from django.db import models


class RegistrationJob(models.Model):
    STATUS_PENDING = "pending"
    STATUS_RUNNING = "running"
    STATUS_COMPLETED = "completed"
    STATUS_STOPPING = "stopping"
    STATUS_STOPPED = "stopped"
    STATUS_FAILED = "failed"

    STATUS_CHOICES = [
        (STATUS_PENDING, "Pending"),
        (STATUS_RUNNING, "Running"),
        (STATUS_COMPLETED, "Completed"),
        (STATUS_STOPPING, "Stopping"),
        (STATUS_STOPPED, "Stopped"),
        (STATUS_FAILED, "Failed"),
    ]

    netlify_url = models.URLField()
    excel_file = models.FileField(upload_to="uploads/")
    start_row = models.PositiveIntegerField(default=101)
    end_row = models.PositiveIntegerField(default=200)
    pdf_filename_start_number = models.PositiveIntegerField()
    pdf_filename_end_number = models.PositiveIntegerField(null=True, blank=True)
    current_filename_number = models.PositiveIntegerField()
    current_processing_row = models.PositiveIntegerField(null=True, blank=True)
    output_folder = models.CharField(max_length=255)
    apply_skip_rules = models.BooleanField(default=True)

    total_checked_rows = models.PositiveIntegerField(default=0)
    skipped_rows = models.PositiveIntegerField(default=0)
    completed_rows = models.PositiveIntegerField(default=0)
    failed_rows = models.PositiveIntegerField(default=0)
    downloaded_pdf_count = models.PositiveIntegerField(default=0)
    job_status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    stop_requested = models.BooleanField(default=False)
    final_error = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Invitation PDF job #{self.pk}"


class StudentRegistrationResult(models.Model):
    RESULT_SKIPPED = "skipped"
    RESULT_COMPLETED = "completed"
    RESULT_FAILED = "failed"

    RESULT_CHOICES = [
        (RESULT_SKIPPED, "Skipped"),
        (RESULT_COMPLETED, "Completed"),
        (RESULT_FAILED, "Failed"),
    ]

    job = models.ForeignKey(
        RegistrationJob,
        on_delete=models.CASCADE,
        related_name="results",
    )
    excel_row_number = models.PositiveIntegerField()
    student_name = models.CharField(max_length=255, blank=True)
    college = models.CharField(max_length=255, blank=True)
    status = models.CharField(max_length=50, blank=True)
    result_status = models.CharField(max_length=20, choices=RESULT_CHOICES)
    saved_pdf_filename = models.CharField(max_length=255, blank=True)
    saved_pdf_path = models.CharField(max_length=1000, blank=True)
    error_message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.student_name or 'Unknown student'} - {self.result_status}"
