from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("registration", "0002_invitation_pdf_job_fields"),
    ]

    operations = [
        migrations.AddField(
            model_name="registrationjob",
            name="job_status",
            field=models.CharField(
                choices=[
                    ("pending", "Pending"),
                    ("running", "Running"),
                    ("completed", "Completed"),
                    ("stopping", "Stopping"),
                    ("stopped", "Stopped"),
                    ("failed", "Failed"),
                ],
                default="pending",
                max_length=20,
            ),
        ),
        migrations.AddField(
            model_name="registrationjob",
            name="stop_requested",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="registrationjob",
            name="final_error",
            field=models.TextField(blank=True),
        ),
    ]
