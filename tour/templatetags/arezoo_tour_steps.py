from django import template
from django.middleware.csrf import get_token
from django.urls import reverse
from django.utils.html import format_html, format_html_join
from django.utils.safestring import mark_safe

register = template.Library()

STEPS = [
    ('view', 'مشاهده تور', 'tour-detail'),
    ('edit', 'ویرایش تور', 'update-tour'),
    ('dates', 'افزودن تاریخ', 'tour_date_plan'),
    ('cities', 'افزودن شهر', 'tour-city-list'),
    ('packages', 'افزودن پکیج', 'add-to-package'),
    ('trip', 'برنامه سفر', 'add_trip_plan'),
    ('related', 'مقصد مرتبط', 'add_related_tour'),
    ('list', 'لیست تورها', 'tour-list'),
]

ACTIVE = {
    'update-tour': 'edit',
    'tour_date_plan': 'dates', 'tour_date_plan_update': 'dates', 'tour_date_plan_hotel_prices': 'dates',
    'tour-city-list': 'cities', 'update-tour-city': 'cities', 'tour-city-update': 'cities',
    'add-to-package': 'packages', 'update-package': 'packages',
    'add_trip_plan': 'trip', 'update_trip_plan': 'trip',
    'add_related_tour': 'related', 'update_related_tour': 'related',
}

TOUR_ID_URLS = ('update-tour', 'tour_date_plan', 'tour-city-list', 'add-to-package', 'add_trip_plan', 'add_related_tour')

CSS = (
    '.ats-wrap{margin:24px 0 20px}'
    '.ats{position:relative;z-index:60;box-sizing:border-box;padding:10px 12px;background:#fff;'
    'border:1px solid #e5e9f2;border-radius:12px;box-shadow:0 6px 18px rgba(28,43,70,.07);direction:rtl}'
    '.ats-list{display:flex;align-items:center;gap:6px;margin:0;padding:0;list-style:none;overflow-x:auto;scrollbar-width:thin}'
    '.ats-list li{flex:0 0 auto}'
    '.ats-list li.ats-end{margin-right:auto}'
    '.ats-list a{display:flex;align-items:center;gap:8px;padding:8px 14px;border-radius:9px;color:#526484;'
    'font-size:13px;font-weight:600;line-height:1.4;text-decoration:none;white-space:nowrap;transition:background .15s,color .15s}'
    '.ats-list a:hover{background:#f0f3ff;color:#364a9c}'
    '.ats-num{display:inline-flex;align-items:center;justify-content:center;width:22px;height:22px;border-radius:50%;'
    'background:#eef1f8;color:#6576ff;font-size:12px;font-weight:700}'
    '.ats-list a.is-active{background:#6576ff;color:#fff}'
    '.ats-list a.is-active .ats-num{background:#fff;color:#6576ff}'
    '.ats-list a.ats-view{border:1px solid #dbe1f0}'
    '.ats-list a.ats-out{color:#364a9c;border:1px solid #dbe1f0}'
    '.ats-sep{width:1px;height:22px;background:#e5e9f2;margin:0 4px}'
    '.ats-trip{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-top:10px;padding:10px 14px;'
    'border-radius:9px;background:#f7f9fc;font-size:13px;color:#364a63}'
    '.ats-trip form{margin:0}'
    '.ats-trip b.on{color:#1ee0ac}.ats-trip b.off{color:#e85347}'
    '.ats-trip button{border:0;border-radius:8px;padding:7px 14px;font-size:13px;font-weight:600;cursor:pointer;color:#fff}'
    '.ats-trip button.to-off{background:#e85347}.ats-trip button.to-on{background:#1ee0ac}'
    '.ats.ats-fix{position:fixed;top:0;z-index:1000;border-radius:0 0 12px 12px}'
)

JS = (
    '(function(){var w=document.currentScript.previousElementSibling,p=w.firstElementChild,n=w.lastElementChild;'
    'function f(){var r=p.getBoundingClientRect();if(r.top<0){p.style.height=n.offsetHeight+"px";n.classList.add("ats-fix");'
    'n.style.left=r.left+"px";n.style.width=r.width+"px";}else{n.classList.remove("ats-fix");p.style.height="";'
    'n.style.left="";n.style.width="";}}'
    'addEventListener("scroll",f,{passive:true});addEventListener("resize",f);f();})();'
)


def _tour(context):
    for key in ('Tour', 'Data', 'tour'):
        obj = context.get(key)
        if obj is not None and getattr(obj, 'pk', None) and hasattr(obj, 'Slug'):
            return obj
    request = context.get('request')
    match = getattr(request, 'resolver_match', None)
    if match and match.url_name in TOUR_ID_URLS:
        tid = match.kwargs.get('id') or match.kwargs.get('pk')
        if tid:
            from tour.models import Tour
            return Tour.objects.filter(pk=tid).first()
    return None


def _url(name, tour):
    try:
        if name == 'tour-detail':
            if not tour.Slug:
                return None
            return reverse(name, args=[tour.id, tour.Slug])
        if name == 'tour-list':
            return reverse(name)
        return reverse(name, args=[tour.id])
    except Exception:
        return None


@register.simple_tag(takes_context=True)
def tour_steps(context):
    tour = _tour(context)
    if tour is None:
        return ''
    request = context.get('request')
    match = getattr(request, 'resolver_match', None)
    active = ACTIVE.get(getattr(match, 'url_name', ''), '')
    items = []
    num = 0
    for key, label, name in STEPS:
        href = _url(name, tour)
        if not href:
            continue
        if key == 'view':
            items.append(format_html('<li><a class="ats-view" href="{}" target="_blank" rel="noopener">{} &#8599;</a></li>', href, label))
            items.append(mark_safe('<li class="ats-sep" aria-hidden="true"></li>'))
        elif key == 'list':
            items.append(format_html('<li class="ats-end"><a class="ats-out" href="{}">{}</a></li>', href, label))
        else:
            num += 1
            cls = 'is-active' if key == active else ''
            items.append(format_html('<li><a class="{}" href="{}"{}><span class="ats-num">{}</span>{}</a></li>',
                                     cls, href, mark_safe(' aria-current="page"') if cls else '', num, label))
    trip = ''
    if active == 'trip' and hasattr(tour, 'show_trip_plan') and request is not None:
        try:
            action = reverse('tour-toggle-trip-plan', args=[tour.id])
        except Exception:
            action = ''
        if action:
            on = bool(tour.show_trip_plan)
            trip = format_html(
                '<div class="ats-trip"><span>نمایش برنامه سفر در صفحه تور: <b class="{}">{}</b></span>'
                '<form method="post" action="{}"><input type="hidden" name="csrfmiddlewaretoken" value="{}">'
                '<button type="submit" class="{}">{}</button></form></div>',
                'on' if on else 'off', 'فعال' if on else 'غیرفعال', action, get_token(request),
                'to-off' if on else 'to-on', 'غیرفعال کردن برنامه سفر' if on else 'فعال کردن برنامه سفر')
    return format_html('<style>{}</style><div class="ats-wrap"><div class="ats-ph"></div>'
                       '<nav class="ats" aria-label="مراحل تور"><ul class="ats-list">{}</ul>{}</nav></div><script>{}</script>',
                       mark_safe(CSS), mark_safe(''.join(str(i) for i in items)), trip, mark_safe(JS))
