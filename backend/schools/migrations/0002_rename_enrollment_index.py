from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [("schools", "0001_initial")]
    operations = [
        migrations.RenameIndex(
            model_name="studentenrollment",
            old_name="schools_st_institu_4c0e1a_idx",
            new_name="schools_stu_institu_2a4a00_idx",
        ),
    ]
