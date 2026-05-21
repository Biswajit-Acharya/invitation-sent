from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("registration", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="registrationjob",
            name="start_row",
            field=models.PositiveIntegerField(default=101),
        ),
        migrations.AddField(
            model_name="registrationjob",
            name="end_row",
            field=models.PositiveIntegerField(default=200),
        ),
        migrations.AddField(
            model_name="registrationjob",
            name="pdf_filename_start_number",
            field=models.PositiveIntegerField(default=1),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name="registrationjob",
            name="current_filename_number",
            field=models.PositiveIntegerField(default=1),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name="registrationjob",
            name="current_processing_row",
            field=models.PositiveIntegerField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="registrationjob",
            name="total_checked_rows",
            field=models.PositiveIntegerField(default=0),
        ),
        migrations.AddField(
            model_name="studentregistrationresult",
            name="excel_row_number",
            field=models.PositiveIntegerField(default=0),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name="studentregistrationresult",
            name="saved_pdf_filename",
            field=models.CharField(blank=True, max_length=255),
        ),
        migrations.AddField(
            model_name="studentregistrationresult",
            name="saved_pdf_path",
            field=models.CharField(blank=True, max_length=1000),
        ),
        migrations.RemoveField(
            model_name="studentregistrationresult",
            name="pdf_file",
        ),
        migrations.RemoveField(
            model_name="studentregistrationresult",
            name="registration_number",
        ),
        migrations.RemoveField(
            model_name="registrationjob",
            name="current_registration_number",
        ),
        migrations.RemoveField(
            model_name="registrationjob",
            name="starting_registration_number",
        ),
        migrations.RemoveField(
            model_name="registrationjob",
            name="total_rows",
        ),
    ]
