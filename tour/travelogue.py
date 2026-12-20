from io import BytesIO

import jdatetime
from django import forms
from django.utils import timezone
from PIL import Image, ImageOps

TRAVEL_PHOTO_LIMIT = 4
TRAVEL_PHOTO_BYTES = 6 * 1024 * 1024
TRAVEL_PHOTO_FORMATS = ('JPEG', 'PNG', 'WEBP')
TRAVEL_PHOTO_PIXELS = 36_000_000
MONTHS = (
    'فروردین', 'اردیبهشت', 'خرداد', 'تیر', 'مرداد', 'شهریور',
    'مهر', 'آبان', 'آذر', 'دی', 'بهمن', 'اسفند',
)
PERSIAN_DIGITS = str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹')


class TravelDateWidget(forms.MultiWidget):
    def __init__(self, choices):
        widgets = [
            forms.Select(choices=[('', label), *options], attrs={'aria-label': label})
            for label, options in zip(('روز', 'ماه', 'سال'), choices)
        ]
        super().__init__(widgets)

    def decompress(self, value):
        if not value:
            return [None, None, None]
        date = jdatetime.date.fromgregorian(date=value)
        return [date.day, date.month, date.year]


class TravelDateField(forms.MultiValueField):
    def __init__(self, **kwargs):
        today = jdatetime.date.fromgregorian(date=timezone.localdate())
        choices = (
            [(day, str(day).translate(PERSIAN_DIGITS)) for day in range(1, 32)],
            list(enumerate(MONTHS, 1)),
            [(year, str(year).translate(PERSIAN_DIGITS)) for year in range(today.year, today.year - 70, -1)],
        )
        fields = [forms.TypedChoiceField(choices=options, coerce=int, empty_value=None) for options in choices]
        super().__init__(
            fields, widget=TravelDateWidget(choices),
            error_messages={'required': 'روز، ماه و سال سفر را انتخاب کنید.', 'invalid': 'تاریخ سفر معتبر نیست.'},
            **kwargs,
        )

    def compress(self, values):
        if not values:
            return None
        if None in values:
            raise forms.ValidationError('روز، ماه و سال سفر را انتخاب کنید.')
        day, month, year = values
        try:
            date = jdatetime.date(year, month, day).togregorian()
        except ValueError as exc:
            raise forms.ValidationError('تاریخ سفر معتبر نیست.') from exc
        if date > timezone.localdate():
            raise forms.ValidationError('تاریخ سفر نمی‌تواند در آینده باشد.')
        return date


class TravelPhotoInput(forms.FileInput):
    allow_multiple_selected = True


class TravelPhotoField(forms.FileField):
    widget = TravelPhotoInput

    def clean(self, uploads, initial=None):
        if len(uploads or ()) > TRAVEL_PHOTO_LIMIT:
            raise forms.ValidationError('برای هر سفرنامه حداکثر ۴ عکس می‌توانید اضافه کنید.')
        photos = []
        for upload in uploads or ():
            upload = super().clean(upload, initial)
            if upload.size > TRAVEL_PHOTO_BYTES:
                raise forms.ValidationError('حجم هر عکس باید حداکثر ۶ مگابایت باشد.')
            try:
                with Image.open(upload) as original:
                    if original.format not in TRAVEL_PHOTO_FORMATS:
                        raise forms.ValidationError('عکس را با فرمت JPG، PNG یا WebP انتخاب کنید.')
                    if original.width * original.height > TRAVEL_PHOTO_PIXELS:
                        raise forms.ValidationError('ابعاد عکس خیلی بزرگ است. نسخه کوچک‌تر آن را انتخاب کنید.')
                    image = ImageOps.exif_transpose(original)
                    image.thumbnail((1600, 1600), Image.Resampling.LANCZOS)
                    if image.mode not in ('RGB', 'RGBA'):
                        image = image.convert('RGBA' if 'transparency' in image.info else 'RGB')
                    output = BytesIO()
                    image.save(output, format='WEBP', quality=80)
                    photos.append((output.getvalue(), image.width, image.height))
            except (OSError, ValueError, Image.DecompressionBombError) as exc:
                raise forms.ValidationError('یکی از عکس‌ها باز نشد. یک عکس JPG، PNG یا WebP انتخاب کنید.') from exc
        return photos
