from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="Job",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("filename", models.CharField(max_length=255)),
                ("file_path", models.CharField(max_length=512)),
                (
                    "status",
                    models.CharField(
                        choices=[
                            ("pending", "Pending"),
                            ("processing", "Processing"),
                            ("completed", "Completed"),
                            ("failed", "Failed"),
                        ],
                        default="pending",
                        max_length=20,
                    ),
                ),
                ("progress", models.IntegerField(default=0)),
                ("row_count_raw", models.IntegerField(default=0)),
                ("row_count_clean", models.IntegerField(default=0)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("completed_at", models.DateTimeField(blank=True, null=True)),
                ("error_message", models.TextField(blank=True, null=True)),
            ],
            options={
                "ordering": ["-created_at"],
            },
        ),
        migrations.CreateModel(
            name="Transaction",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("txn_id", models.CharField(blank=True, max_length=100)),
                ("date", models.DateField(blank=True, null=True)),
                ("merchant", models.CharField(blank=True, max_length=255)),
                ("amount", models.DecimalField(blank=True, decimal_places=2, max_digits=18, null=True)),
                ("currency", models.CharField(blank=True, max_length=10)),
                ("status", models.CharField(blank=True, max_length=50)),
                ("category", models.CharField(blank=True, max_length=100)),
                ("account_id", models.CharField(blank=True, max_length=100)),
                ("notes", models.TextField(blank=True)),
                ("is_anomaly", models.BooleanField(default=False)),
                ("anomaly_reason", models.TextField(blank=True, null=True)),
                ("llm_category", models.CharField(blank=True, max_length=100, null=True)),
                ("llm_raw_response", models.TextField(blank=True, null=True)),
                ("llm_failed", models.BooleanField(default=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("job", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="transactions", to="jobs.job")),
            ],
            options={
                "ordering": ["created_at"],
            },
        ),
        migrations.CreateModel(
            name="JobSummary",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("total_spend_inr", models.DecimalField(decimal_places=2, default=0, max_digits=18)),
                ("total_spend_usd", models.DecimalField(decimal_places=2, default=0, max_digits=18)),
                ("top_merchants", models.JSONField(default=list)),
                ("anomaly_count", models.IntegerField(default=0)),
                ("narrative", models.TextField(blank=True)),
                ("risk_level", models.CharField(default="low", max_length=20)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("job", models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name="summary", to="jobs.job")),
            ],
        ),
    ]
