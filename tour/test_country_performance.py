import json
import re
from datetime import date

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from theme.models import index_page
from tour.models import Country, Tour
from tour.templatetags.responsive_img import lazy_body_images


class ArticleImageLoadingTests(SimpleTestCase):
    def test_defers_only_images_with_declared_dimensions_and_no_loading_policy(self):
        sized = '<IMG src="a.webp" alt="a > b" width="640" height="320"/>'
        unsized = '<img src="b.webp" width="640">'
        explicit = '<img loading="eager" src="c.webp" width="640" height="320">'
        unknown = '<img src="d.webp" width="100%" height="320">'
        literal = '<!-- <img src="comment.webp" width="640" height="320"> -->'
        html = '\n'.join((sized, unsized, explicit, unknown, literal))
        expected = html.replace('<IMG ', '<IMG loading="lazy" ', 1)

        self.assertEqual(lazy_body_images(html), expected)
        self.assertEqual(lazy_body_images(expected), expected)


class CountryListingPerformanceTests(TestCase):
    def test_country_renders_cards_and_schema_with_the_early_asset_links(self):
        index_page.objects.create(pk=1)
        country = Country.objects.create(
            TitleC='کشور آزمایشی',
            slug='test-country',
            country_iamge='country.webp',
            Flagimg='flag.webp',
            Description='<img src="/media/article.webp" width="640" height="320">',
        )
        tour = Tour.objects.create(
            Creator=get_user_model().objects.create(username='tour-editor'),
            Title='تور آزمایشی',
            Slug='test-tour',
            Tcountry=country,
            DayCount='4',
            NightCount='3',
            StartDate=date(2027, 3, 21),
            EndDate=date(2027, 3, 24),
        )
        response = self.client.get(reverse('all-tour-country', args=[country.slug, country.pk]))
        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        hero_url = country.country_iamge.url
        head = html.partition('</head>')[0]
        self.assertEqual(len(re.findall(
            rf'<link\s+rel="preload"\s+as="image"\s+href="{re.escape(hero_url)}"\s+fetchpriority="high">', head,
        )), 1)
        self.assertContains(response, '<script src="/static/slider/vendors/jquery.min.js" defer></script>')
        self.assertContains(response, '<img loading="lazy" src="/media/article.webp" width="640" height="320">')
        card = html.index(tour.get_absolute_url())
        schema = re.search(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', html, re.S)
        self.assertGreater(schema.start(), card)
        graph = json.loads(schema.group(1))['@graph']
        listing = next(node for node in graph if node.get('@type') == 'ItemList')
        self.assertEqual([entry['item']['name'] for entry in listing['itemListElement']], [tour.Title])
