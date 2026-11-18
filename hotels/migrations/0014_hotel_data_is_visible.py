from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('hotels', '0013_hotel_data_short_url'),
    ]

    operations = [
        migrations.AddField(
            model_name='hotel_data',
            name='is_visible',
            field=models.BooleanField(default=True),
        ),
    ]
