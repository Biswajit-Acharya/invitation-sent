from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("registration", "0004_registrationjob_pdf_filename_end_number"),
    ]

    operations = [
        migrations.AddField(
            model_name="registrationjob",
            name="apply_skip_rules",
            field=models.BooleanField(default=True),
        ),
    ]
