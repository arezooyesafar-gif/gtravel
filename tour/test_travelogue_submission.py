import json
from datetime import date
from io import BytesIO
from unittest.mock import patch
from uuid import uuid4

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from PIL import Image

from tour.models import PMemories, PMemoryPhoto


def uploaded_photo(name):
    buffer = BytesIO()
    Image.new('RGB', (32, 24), '#155677').save(buffer, format='PNG')
    return SimpleUploadedFile(name, buffer.getvalue(), content_type='image/png')


class TravelogueSubmissionTests(TestCase):
    def setUp(self):
        quote = patch('aps.context_processors.get_exchange_quote', return_value={'rate': 170000}, create=True)
        quote.start()
        self.addCleanup(quote.stop)

    def submission(self, **fields):
        return {
            'submission_key': str(uuid4()),
            'Name': 'سارا',
            'Family': 'رضایی',
            'Mobile': '۰۹۱۲۳۴۵۶۷۸۹',
            'destination': 'مسکو، روسیه',
            'travel_date_0': '1',
            'travel_date_1': '1',
            'travel_date_2': '1404',
            'Message': 'سفر عالی بود.',
            **fields,
        }

    def test_form_accepts_jalali_date_and_free_text_destination_without_email(self):
        path = reverse('memories')
        page = self.client.get(path)
        self.assertContains(page, 'name="travel_date_0"')
        self.assertContains(page, 'name="destination"')
        self.assertNotContains(page, 'name="Email"')

        response = self.client.post(path, self.submission(), follow=True)
        self.assertContains(response, 'سفرنامه‌تان ثبت شد')
        memo = PMemories.objects.get()
        self.assertEqual(memo.travel_date, date(2025, 3, 21))
        self.assertEqual(memo.destination, 'مسکو، روسیه')
        self.assertEqual(memo.Email, '')
        self.assertEqual(memo.Mobile, '09123456789')
        self.assertFalse(memo.publish)

    def test_photo_order_escaping_and_moderation(self):
        story = self.submission(
            Message='',
            story_parts=json.dumps(['قبل <script>alert(1)</script>', 'بین دو عکس', 'بعد']),
            story_photos=[uploaded_photo('one.png'), uploaded_photo('two.png')],
        )
        response = self.client.post(reverse('memories'), story, HTTP_ACCEPT='application/json')
        self.assertEqual(response.status_code, 200, response.content)
        memo = PMemories.objects.get()
        first, second = memo.travel_photos.order_by('pk')
        first_url = reverse('memory-photo', args=[first.pk])
        second_url = reverse('memory-photo', args=[second.pk])
        self.assertLess(memo.Message.index('قبل'), memo.Message.index(first_url))
        self.assertLess(memo.Message.index(first_url), memo.Message.index('بین دو عکس'))
        self.assertLess(memo.Message.index('بین دو عکس'), memo.Message.index(second_url))
        self.assertIn('&lt;script&gt;', memo.Message)
        self.assertNotIn('<script>', memo.Message)

        detail_url = reverse('read-jounery', args=[memo.pk])
        self.assertEqual(self.client.get(first_url).status_code, 404)
        self.assertEqual(self.client.get(detail_url).status_code, 404)
        memo.publish = True
        memo.save(update_fields=['publish'])
        self.assertEqual(self.client.get(first_url)['Content-Type'], 'image/webp')
        self.assertContains(self.client.get(detail_url), first_url)
        listing = self.client.get(reverse('memories'))
        self.assertContains(listing, 'سفر به مسکو، روسیه')
        self.assertContains(listing, first_url, count=1)
        self.assertNotContains(listing, second_url)

    def test_invalid_date_and_image_leave_no_partial_submission(self):
        response = self.client.post(reverse('memories'), self.submission(
            travel_date_0='31', travel_date_1='12',
            story_parts=json.dumps(['قبل', 'بعد']),
            story_photos=[SimpleUploadedFile('fake.png', b'not an image', content_type='image/png')],
        ), HTTP_ACCEPT='application/json')
        self.assertEqual(response.status_code, 400)
        self.assertIn('travel_date', response.json()['errors'])
        self.assertIn('story_photos', response.json()['errors'])
        self.assertFalse(PMemories.objects.exists())
        self.assertFalse(PMemoryPhoto.objects.exists())

    def test_retry_uses_the_same_submission_and_contact_details_need_admin_access(self):
        data = self.submission()
        for _ in range(2):
            response = self.client.post(reverse('memories'), data, HTTP_ACCEPT='application/json')
            self.assertEqual(response.status_code, 200)
        self.assertEqual(PMemories.objects.count(), 1)
        self.assertEqual(self.client.get(reverse('ajax_memories_list')).status_code, 302)
