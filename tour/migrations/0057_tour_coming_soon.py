from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('tour', '0056_alter_city_description'),
    ]

    operations = [
        migrations.AddField(
            model_name='tour',
            name='coming_soon',
            field=models.BooleanField(default=False, verbose_name='به زودی'),
        ),
    ]
