# Generated for the student registration automation project.
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="RegistrationJob",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("netlify_url", models.URLField()),
                ("excel_file", models.FileField(upload_to="uploads/")),
                ("starting_registration_number", models.PositiveIntegerField()),
                ("current_registration_number", models.PositiveIntegerField()),
                ("output_folder", models.CharField(max_length=255)),
                ("total_rows", models.PositiveIntegerField(default=0)),
                ("skipped_rows", models.PositiveIntegerField(default=0)),
                ("completed_rows", models.PositiveIntegerField(default=0)),
                ("failed_rows", models.PositiveIntegerField(default=0)),
                ("downloaded_pdf_count", models.PositiveIntegerField(default=0)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.CreateModel(
            name="StudentRegistrationResult",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("student_name", models.CharField(blank=True, max_length=255)),
                ("college", models.CharField(blank=True, max_length=255)),
                ("status", models.CharField(blank=True, max_length=50)),
                ("registration_number", models.PositiveIntegerField(blank=True, null=True)),
                (
                    "result_status",
                    models.CharField(
                        choices=[
                            ("skipped", "Skipped"),
                            ("completed", "Completed"),
                            ("failed", "Failed"),
                        ],
                        max_length=20,
                    ),
                ),
                ("error_message", models.TextField(blank=True)),
                ("pdf_file", models.FileField(blank=True, upload_to="downloaded_pdfs/")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                (
                    "job",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="results",
                        to="registration.registrationjob",
                    ),
                ),
            ],
            options={"ordering": ["id"]},
        ),
    ]
