from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("assessments", "0002_live_quiz")]
    operations = [
        migrations.AddField(
            model_name="livequizsession",
            name="remaining_seconds",
            field=models.PositiveIntegerField(blank=True, null=True),
        ),
    ]
