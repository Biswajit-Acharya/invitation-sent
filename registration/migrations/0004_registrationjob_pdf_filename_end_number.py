from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("registration", "0003_job_live_progress_fields"),
    ]

    operations = [
        migrations.AddField(
            model_name="registrationjob",
            name="pdf_filename_end_number",
            field=models.PositiveIntegerField(blank=True, null=True),
        ),
    ]
