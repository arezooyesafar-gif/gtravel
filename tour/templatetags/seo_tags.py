import html
import re

from django import template
from django.utils.encoding import escape_uri_path

register = template.Library()

SITE = 'https://arezoosafar.com'


@register.simple_tag(takes_context=True)
def canonical_url(context):
    request = context.get('request')
    if request is None:
        return SITE + '/'
    url = SITE + escape_uri_path(request.path)
    page = request.GET.get('page', '')
    if page.isdigit() and int(page) > 1:
        url += '?page=' + page
    return url


@register.filter
def plain_text(value):
    if not value:
        return ''
    text = re.sub(r'<[^>]+>', ' ', str(value))
    text = html.unescape(text)
    return re.sub(r'\s+', ' ', text).strip()
