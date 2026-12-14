from django.db import migrations, models
import django.db.models.deletion


def create_nowruz_page(apps, schema_editor):
    Page = apps.get_model('pages', 'pages')
    database = schema_editor.connection.alias
    page, created = Page.objects.using(database).get_or_create(
        slug='nowruz',
        defaults={
            'title': 'تور نوروز ۱۴۰۶',
            'publish': True,
            'short_content': 'مقصد سفر نوروزی‌تان را انتخاب کنید و قیمت و تاریخ حرکت تورها را ببینید.',
            'meta_desc': 'تور نوروز ۱۴۰۶ آرزوی سفر. تاریخ حرکت، مدت سفر و قیمت پکیج‌های نوروزی را مقایسه کنید.',
        },
    )
    if created:
        FAQ = apps.get_model('pages', 'PageFAQ')
        FAQ.objects.using(database).bulk_create([
            FAQ(page=page, position=1, question='چطور تورهای نوروزی یک کشور را پیدا کنم؟',
                answer='روی آیکون کشور مورد نظر بزنید تا تورهای همان مقصد در لیست نمایش داده شوند.'),
            FAQ(page=page, position=2, question='قیمت و تاریخ حرکت هر تور را از کجا ببینم؟',
                answer='قیمت و تاریخ حرکت در کارت هر تور درج شده است. برای دیدن پکیج‌ها و اطلاعات بیشتر، مشاهده جزئیات را انتخاب کنید.'),
        ])


class Migration(migrations.Migration):
    dependencies = [('pages', '0001_initial')]

    operations = [
        migrations.CreateModel(
            name='PageFAQ',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('question', models.CharField(max_length=300, verbose_name='سوال')),
                ('answer', models.TextField(verbose_name='پاسخ')),
                ('position', models.PositiveIntegerField(default=0, verbose_name='ترتیب')),
                ('page', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='faqs', to='pages.pages')),
            ],
            options={'ordering': ('position', 'pk')},
        ),
        migrations.RunPython(create_nowruz_page, migrations.RunPython.noop),
    ]
