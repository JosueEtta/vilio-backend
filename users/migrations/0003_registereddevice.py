# Generated for VIL-006.
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("users", "0002_loginattempt_alter_user_email_emailverification"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="RegisteredDevice",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("device_identifier", models.CharField(max_length=255)),
                ("device_name", models.CharField(max_length=255)),
                ("device_type", models.CharField(max_length=30)),
                ("registered_at", models.DateTimeField(default=django.utils.timezone.now)),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="registered_devices", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "db_table": "registered_device",
                "ordering": ("registered_at",),
            },
        ),
        migrations.AddConstraint(
            model_name="registereddevice",
            constraint=models.UniqueConstraint(fields=("user", "device_identifier"), name="users_device_user_identifier_unique"),
        ),
    ]
