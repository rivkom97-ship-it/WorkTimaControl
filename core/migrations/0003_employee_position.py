from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0002_advance_payment_shift"),
    ]

    operations = [
        migrations.AddField(
            model_name="employee",
            name="position",
            field=models.CharField(
                blank=True,
                default="",
                max_length=100,
                verbose_name="Должность",
            ),
            preserve_default=False,
        ),
    ]
