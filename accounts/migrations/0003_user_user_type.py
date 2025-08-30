# Généré par Django 5.1.4 le 27-04-2025 17:02

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0002_token"),
    ]

    operations = [
        migrations.AddField(
            model_name="user",
            name="user_type",
            field=models.CharField(
                choices=[("CANDIDATE", "Candidat"), ("RECRUITER", "Recruteur")],
                default="CANDIDATE", 
                max_length=20,
            ),
        ),
    ]
