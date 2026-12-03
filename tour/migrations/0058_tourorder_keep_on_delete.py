import django.db.models.deletion
from django.db import migrations, models


def fill_titles(apps, schema_editor):
    TourOrder = apps.get_model('tour', 'TourOrder')
    for o in TourOrder.objects.filter(OrderTour__isnull=False, tour_title='').select_related('OrderTour'):
        TourOrder.objects.filter(pk=o.pk).update(tour_title=(o.OrderTour.Title or '')[:500])


class Migration(migrations.Migration):

    dependencies = [
        ('tour', '0057_tour_coming_soon'),
    ]

    operations = [
        migrations.AddField(
            model_name='tourorder',
            name='tour_title',
            field=models.CharField(blank=True, default='', editable=False, max_length=500, verbose_name='عنوان تور'),
        ),
        migrations.AlterField(
            model_name='tourorder',
            name='OrderTour',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to='tour.tour'),
        ),
        migrations.AlterField(
            model_name='tourorder',
            name='Orderpackage',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to='tour.package'),
        ),
        migrations.RunPython(fill_titles, migrations.RunPython.noop),
    ]
