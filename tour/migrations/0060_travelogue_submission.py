from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [('tour', '0054_package_transfer_m1hotel_package_transfer_m2hotel_and_more')]

    operations = [
        migrations.AlterField(
            model_name='pmemories',
            name='Email',
            field=models.CharField(blank=True, max_length=100),
        ),
        migrations.AddField(
            model_name='pmemories',
            name='travel_date',
            field=models.DateField('تاریخ سفر', blank=True, null=True),
        ),
        migrations.AddField(
            model_name='pmemories',
            name='destination',
            field=models.CharField('مقصد سفر', blank=True, max_length=160),
        ),
        migrations.AddField(
            model_name='pmemories',
            name='submission_key',
            field=models.UUIDField(editable=False, null=True, unique=True),
        ),
        migrations.CreateModel(
            name='PMemoryPhoto',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('image', models.BinaryField(editable=False)),
                ('memory', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='travel_photos',
                    to='tour.pmemories',
                )),
            ],
        ),
    ]
