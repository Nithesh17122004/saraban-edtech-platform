from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [("accounts", "0001_initial")]
    operations = [
        migrations.RenameIndex(
            model_name="membership",
            old_name="accounts_me_institu_2a1d1f_idx",
            new_name="accounts_me_institu_2e57d0_idx",
        ),
    ]
