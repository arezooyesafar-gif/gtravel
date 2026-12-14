"""Nowruz listing entry points for GTravel installations with the original tour URL."""

import json
from html import unescape
from math import ceil

from django.core.paginator import Paginator
from django.db import models as M
from django.db.models import Q
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.html import strip_tags
from django.views.decorators.cache import never_cache

from pages.dataset import get_colm_tree_pages, get_colm_two_pages
from pages.models import NOWRUZ_PAGE_SLUG, pages
from theme.models import index_page
from tour.dataset import get_top_pages, get_tours_country_list, tour_cities_bulk
from tour.listing import destination_rows, prepare_destination_tours
from tour.models import AirLineData, City, Country, Package, Tour, TourCity, related_tour_city, viewCounter

from .nowruz_assets import NOWRUZ_DESTINATION_PHOTOS, asset_url


def get_norooz_tours():
    return Tour.objects.filter(PubTour=True, norooz=True).select_related(
        'Tcountry', 'Tcity', 'origin_city',
    ).order_by('-id')


def nowruz_redirect(request):
    response = redirect("norooz_tours", permanent=True)
    query = request.META.get("QUERY_STRING")
    if query:
        response["Location"] += "?" + query
    return response


@never_cache
def nowruz_landing(request):
    page = get_object_or_404(pages, slug=NOWRUZ_PAGE_SLUG)
    orbit_preview = request.GET.get('view') != 'aircraft'
    image_version = '?v=20261214-webp' if orbit_preview else ''
    viewCounter.objects.filter(pk=1).update(toursView=M.F('toursView') + 1)
    tours = get_norooz_tours()
    countries = list(Country.objects.filter(
        pk__in=tours.order_by().values('Tcountry_id'),
    ).order_by('menu_order', 'TitleC'))
    scenes = []
    gallery_countries = []
    for country in countries:
        slug = country.slug.lower()
        image_url = mobile_url = thumb_url = ''
        if orbit_preview and slug in NOWRUZ_DESTINATION_PHOTOS:
            base = f'images/nowruz-hero/{slug}'
            image_url = asset_url(f'{base}.webp') + image_version
            mobile_url = asset_url(f'{base}-mobile.webp') + image_version
            thumb_url = asset_url(f'{base}-thumb.webp') + image_version
        elif country.country_iamge:
            image_url = country.country_iamge.url
        elif slug in NOWRUZ_DESTINATION_PHOTOS:
            image_url = asset_url(f'images/nowruz-destinations/{slug}.webp') + '?v=2'
        gallery_countries.append((country, thumb_url))
        if image_url:
            scenes.append((country, image_url, mobile_url, thumb_url))
    related_cities = related_tour_city.objects.filter(tour__in=tours).values('city_id')
    cities = City.objects.filter(
        Q(pk__in=tours.values('Tcity_id')) | Q(pk__in=related_cities),
    ).order_by('Name')
    default_banner = 'nowruz-hero/coast.webp' if orbit_preview else 'nowruz-aircraft-view.webp'
    mobile_banner = 'nowruz-hero/coast-mobile.webp' if orbit_preview else 'nowruz-aircraft-view-mobile.webp'
    saved_body = page.content or ''
    body_text = unescape(strip_tags(saved_body)).strip()
    context = {
        'nowruz_page': page,
        'nowruz_body': saved_body if body_text not in {'0', '۰'} else '',
        'nowruz_orbit_preview': orbit_preview,
        'nowruz_cabin_tall': asset_url('images/nowruz-aircraft-tall.webp'),
        'nowruz_cabin_wide': asset_url('images/nowruz-aircraft-wide.webp'),
        'nowruz_banner_wide': orbit_preview and not page.page_image,
        'nowruz_banner_window': page.page_image.url if page.page_image else asset_url(f'images/{mobile_banner}') + image_version,
        'nowruz_scenes': scenes,
        'nowruz_banner': page.page_image.url if page.page_image else asset_url(f'images/{default_banner}') + image_version,
        'nowruz_gallery_countries': gallery_countries,
        'set': index_page.objects.get(id=1),
        'reseller_menu': get_top_pages(),
        'tour_countries': get_tours_country_list(),
        'footer_2': get_colm_two_pages(),
        'footer_3': get_colm_tree_pages(),
        'countries': [(country, None) for country in countries],
        'dest_cities': cities,
        'airlines': AirLineData.objects.filter(
            pk__in=TourCity.objects.filter(TourName__in=tours).values('Airline_id'),
        ).order_by('AirLineTitle'),
        'all_faqs': page.faqs.all(),
        'meta_robots': 'INDEX,FOLLOW',
        'skip_jalali_datepicker': True,
        **nowruz_listing_page(tours, request.GET.get('page'),
                             show_all=orbit_preview and request.GET.get('show') == 'all'),
    }
    return render(request, 'ui/nowruz/legacy-listing.html', context)


def nowruz_listing_page(tours, page_number, *, sort=None, descending=False, minimum=None, maximum=None,
                        cities_by_tour=None, show_all=False):
    tours = list(tours)
    prepare_destination_tours(tours)

    def price(tour):
        return (tour.listing['price'] or {}).get('total_toman')

    if minimum is not None or maximum is not None:
        low = minimum if minimum is not None else 0
        high = maximum if maximum is not None else float('inf')
        tours = [tour for tour in tours if (total := price(tour)) is not None and low <= total <= high]

    sort_values = {
        'price': price,
        'date': lambda tour: tour.listing['departure'].toordinal() if tour.listing['departure'] else None,
        'duration': lambda tour: int(tour.NightCount) if str(tour.NightCount).isdecimal() else None,
    }
    if sort in sort_values:
        def sort_key(tour):
            value = sort_values[sort](tour)
            return (value is None, 0 if value is None else -value if descending else value)

        tours.sort(key=sort_key)

    page = Paginator(tours, max(1, len(tours)) if show_all else 11).get_page(page_number)
    highest = max((price(tour) or 0 for tour in tours), default=0)
    return {
        'pubTours': destination_rows(page, tour_cities_bulk(page) if cities_by_tour is None else cities_by_tour),
        'tours_list': page,
        'nowruz_listing': True,
        'nowruz_price_max': max(5_000_000, ceil(highest / 5_000_000) * 5_000_000),
    }


def nowruz_results(request):
    params = request.GET
    tours = get_norooz_tours()
    sort = params.get('sort')
    descending = params.get('direction') == 'desc'
    show_all = params.get('showAll') == '1'
    if show_all:
        context = nowruz_listing_page(tours, 1, show_all=True, sort=sort, descending=descending)
    else:
        def selections(name):
            values = json.loads(params.get(name, '[]'))
            if not isinstance(values, list) or not all(str(value).isdecimal() for value in values):
                raise ValueError(f'Invalid {name}')
            return values

        try:
            countries = selections('selectedCountry')
            cities = selections('selectedCity')
            hotels = selections('hotelRate')
            airlines = selections('airlines')
        except ValueError:
            return HttpResponseBadRequest('Invalid tour filters.')

        if countries:
            tours = tours.filter(Tcountry_id__in=countries)
        if cities:
            related = related_tour_city.objects.filter(city_id__in=cities).values('tour_id')
            tours = tours.filter(Q(Tcity_id__in=cities) | Q(pk__in=related))
        if airlines:
            flights = TourCity.objects.filter(Airline_id__in=airlines).values('TourName_id')
            tours = tours.filter(pk__in=flights)
        if hotels:
            packages = Package.objects.filter(HotelName__HotelRating__in=hotels).values('TourName_id')
            tours = tours.filter(pk__in=packages)
        if params.get('dayCount'):
            tours = tours.filter(DayCount=params['dayCount'])

        minimum = params.get('fromPrice', '')
        maximum = params.get('toPrice', '')
        context = nowruz_listing_page(
            tours, params.get('page'), sort=sort, descending=descending,
            minimum=int(minimum) if minimum.isdecimal() else None,
            maximum=int(maximum) if maximum.isdecimal() else None,
        )
    context['destination_filters_applied'] = True
    return render(request, 'ui/nowruz/results.html', context)
