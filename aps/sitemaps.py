from django.contrib.sitemaps import Sitemap
from django.urls import reverse
from tour.models import *
from blog.models import *
from hotels.models import *


def _norm_path(p):
    from urllib.parse import unquote, urlsplit
    p = unquote(urlsplit(p).path if '://' in p else p.split('?')[0])
    return p or '/'


def _strip_slash(p):
    return p.rstrip('/') or '/'


def _redirected_paths():
    try:
        from staff.models import RedirectRule
        blocked = set()
        for old, new in RedirectRule.objects.values_list('old_path', 'new_path'):
            old_p = _norm_path(old or '')
            new_p = _norm_path(new) if new else ''
            if new_p and _strip_slash(new_p) == _strip_slash(old_p):
                continue
            blocked.add(old_p)
        return blocked
    except Exception:
        return set()


class RedirectAwareSitemap(Sitemap):
    def get_urls(self, page=1, site=None, protocol=None):
        urls = super().get_urls(page=page, site=site, protocol=protocol)
        try:
            blocked = _redirected_paths()
            if not blocked:
                return urls
            kept = []
            for u in urls:
                p = _norm_path(u['location'])
                if p in blocked or (p + '/') in blocked:
                    continue
                kept.append(u)
            return kept
        except Exception:
            return urls


class blogSitemap(RedirectAwareSitemap):
    changefreq = "weekly"
    priority = 0.8
    protocol = 'https'

    def items(self):
        from staff.models import RedirectRule
        posts = blogPosts.objects.filter(Publish=True)
        redirected = set()
        for old_path in RedirectRule.objects.filter(old_path__startswith='/blog/').values_list('old_path', flat=True):
            parts = old_path.strip('/').split('/')
            if len(parts) >= 2 and parts[1].isdigit():
                redirected.add(int(parts[1]))
        if redirected:
            posts = posts.exclude(id__in=redirected)
        return posts

    def lastmod(self, obj):
        return obj.PubDate

    def location(self, obj):
        return '/blog/%s/%s' % (obj.id, obj.slug)

class tourContrySitemap(RedirectAwareSitemap):
    changefreq = "daily"
    priority = 1.0
    protocol = 'https'

    def items(self):
        return Country.objects.filter(tocountry__PubTour=True, tocountry__isnull=False).distinct()


    def location(self, obj):
        return '/%s/%s/all-tour' % (obj.slug, obj.id)

class tourCitySitemap(RedirectAwareSitemap):
    changefreq = "daily"
    priority = 1.0
    protocol = 'https'

    def items(self):
        return City.objects.filter(tour_city__PubTour=True, tour_city__isnull=False).distinct()


    def location(self, obj):
        return '/%s/%s/city-tours' % (obj.slug, obj.id)

class tourSitemap(RedirectAwareSitemap):
    changefreq = "daily"
    priority = 1.0
    protocol = 'https'

    def items(self):
        return Tour.objects.filter(PubTour=True)

    def lastmod(self, obj):
        return obj.updateDate

    def location(self, obj):
        return '/tour/%s/%s' % (obj.id, obj.Slug)

class hotelSitemap(RedirectAwareSitemap):
    changefreq = "daily"
    priority = 1.0
    protocol = 'https'

    def items(self):
        return Hotel_Data.objects.filter(is_visible=True)

    def location(self, obj):
        return obj.get_absolute_url()

class hotelCountrySitemap(RedirectAwareSitemap):
    changefreq = "daily"
    priority = 1.0
    protocol = 'https'

    def items(self):
        return Country.objects.filter(hotel_country__isnull=False).distinct()

    def location(self, obj):
        return '/all-country-hotel/%s/%s' % (obj.id, obj.slug)

class hotelCitySitemap(RedirectAwareSitemap):
    changefreq = "daily"
    priority = 1.0
    protocol = 'https'

    def items(self):
        return City.objects.filter(hotel_city__isnull=False).distinct()

    def location(self, obj):
        return '/all-hotel/%s/%s' % (obj.id, obj.slug)

class StaticSitemap(RedirectAwareSitemap):
    changefreq = "monthly"
    priority = 1.0
    protocol = 'https'

    def items(self):
        return ['index-page', 'blog', "all-hotel",
            "all-tour", "norooz_tours",
            "about-us", "contact-us",]

    def location(self, item):
        return reverse(item)