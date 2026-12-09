from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('tour', '0058_tourorder_keep_on_delete'),
    ]

    operations = [
        migrations.AddField(
            model_name='tour',
            name='show_trip_plan',
            field=models.BooleanField(default=True, verbose_name='نمایش برنامه سفر'),
        ),
    ]
