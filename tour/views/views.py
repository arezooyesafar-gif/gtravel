from django.db import IntegrityError
from django.db.models import OuterRef, Subquery
from django.urls import reverse
from django.views.decorators.http import require_safe
from django.shortcuts import get_object_or_404
from django.http import JsonResponse
from tour.travelogue import TRAVEL_PHOTO_BYTES, TRAVEL_PHOTO_LIMIT
from blog.dataset import get_all_blog_posts, get_all_blog_cats
from hotels.forms import CreateHotelMenuForm
from hotels.models import Hotel_Menu
from tour.dataset import *
from django.core.cache import cache
from django.contrib import messages
from django.shortcuts import render, redirect
from tour.forms import *
from django.core.paginator import Paginator
import csv
from django.http import HttpResponse
from tour.pms_manager import *


@superuser_required(login_url='login')
def Dashboard(request):
    hotellist = get_all_hotels().count()
    gte_hotels = get_all_gte_hotels()
    prc_hotels = get_all_price_hotels().count
    tourlist = get_all_pub_tours_admin()
    alltours = get_all_tours().count()
    unpub_tours = get_all_unpub_tours().count()
    posts = get_all_blog_posts()
    cats = get_all_blog_cats().count()
    pub_post = get_all_blog_posts().filter(Publish=True).count()
    views = viewCounter.objects.get(id=1)
    user = request.user.id
    user = User.objects.get(id=user)
    airlinelist = AirLineData.objects.all().order_by('-id')
    packagelist = Package.objects.all()
    context = {
        'Packages': packagelist,
        'Tours': tourlist,
        'alltours': alltours,
        'unpub_tours': unpub_tours,
        'Hotels': hotellist,
        'gte_hotels': gte_hotels,
        'prc_hotels': prc_hotels,
        'posts': posts,
        'top_post': posts.order_by('-viewCount')[:4],
        'new_post': posts.order_by('-id')[:4],
        'low_post': posts.order_by('viewCount')[:4],
        'cats': cats,
        'pub_post': pub_post,
        'Airlines': airlinelist,
        'UserInfo': user,
        'Views': views
    }
    return render(request, 'admin-dashboard/dashboard.html', context)


# Hotel Menu CRUD
@superuser_required(login_url='login')
def CreateHotelMenu(request):
    forms = CreateHotelMenuForm()
    if request.method == 'POST':
        forms = CreateHotelMenuForm(request.POST)
        if forms.is_valid():
            forms.save()
            menus = Hotel_Menu.objects.all()
            context = {
                'form': forms,
                'Data': menus
            }
            return render(request, 'hotel/create-hotel-menu.html', context)
        else:
            menus = Hotel_Menu.objects.all()
            message = messages.error(request, 'به منظور ذخیره اطلاعات ایرلاین لطفا تمام فیلدها را تکمیل نمایید')
            context = {
                'form': forms,
                'message': message,
                'Data': menus
            }
            return render(request, 'hotel/create-hotel-menu.html', context)
    menus = Hotel_Menu.objects.all()
    context = {
        'form': forms,
        'Data': menus
    }
    return render(request, 'hotel/create-hotel-menu.html', context)


@superuser_required(login_url='login')
def UpdateHotelMenu(request, id):
    menu = Hotel_Menu.objects.get(id=id)
    forms = CreateHotelMenuForm(instance=menu)
    if request.method == 'POST':
        forms = CreateHotelMenuForm(request.POST, instance=menu)
        if forms.is_valid():
            forms.save()
            menus = Hotel_Menu.objects.all()
            return redirect('create-hotel-menu')
        else:
            menus = Hotel_Menu.objects.all()
            message = messages.error(request, 'به منظور ذخیره اطلاعات ایرلاین لطفا تمام فیلدها را تکمیل نمایید')
            context = {
                'form': forms,
                'message': message,
                'Data': menus
            }
            return render(request, 'hotel/create-hotel-menu.html', context)
    menus = Hotel_Menu.objects.all()
    context = {
        'form': forms,
        'Data': menus
    }
    return render(request, 'hotel/create-hotel-menu.html', context)


@superuser_required(login_url='login')
def DeleteHotelMenu(request, id):
    menu = Hotel_Menu.objects.get(id=id)
    menu.delete()
    return redirect('create-hotel-menu')


# Order Functions
@superuser_required(login_url='login')
def OrderUpdate(request, id):
    order = TourOrder.objects.get(id=id)
    docs = OrderDoc.objects.filter(ordernum=order)
    ordertime = order.OrderTime
    forms = orderUpdateForm(instance=order)
    if request.method == 'POST':
        forms = orderUpdateForm(request.POST, request.FILES, instance=order)
        if forms.is_valid():
            orup = forms.save(commit=False)
            orup.OrderTime = ordertime
            orup.OrderPack = order.OrderPack
            orup.save()
            return redirect('order-list')
    context = {
        'Form': forms,
        'Order': order,
        'docs': docs
    }
    return render(request, 'tour/order-update.html', context)


@superuser_required(login_url='login')
def OrderDelete(request, id):
    order = TourOrder.objects.get(id=id)
    order.delete()
    return redirect('order-list')


@superuser_required(login_url='login')
def OrderInbox(request):
    from django.utils import timezone
    request.session['seen_order'] = timezone.now().isoformat()
    orders = TourOrder.objects.all()
    paginator = Paginator(orders, 15)
    PageNumber = request.GET.get('page')
    orderList = paginator.get_page(PageNumber)
    context = {
        'OrderList': orderList
    }
    return render(request, 'tour/order-list.html', context)




def PMemoriesCreate(request):
    submitted = request.method == 'POST'
    wants_json = request.headers.get('Accept') == 'application/json'
    form = PublicMemoriesForm(request.POST, request.FILES) if submitted else PublicMemoriesForm()
    if submitted:
        if form.is_valid():
            try:
                form.save_submission()
            except IntegrityError:
                key = form.cleaned_data['submission_key']
                if key is None or not PMemories.objects.filter(submission_key=key).exists():
                    raise
            confirmation = 'سفرنامه‌تان ثبت شد و بعد از بررسی در سایت منتشر می‌شود.'
            if wants_json:
                return JsonResponse({'message': confirmation})
            messages.success(request, confirmation)
            return redirect(reverse('memories') + '#memory-submission')
        if wants_json:
            return JsonResponse({'errors': form.errors.get_json_data()}, status=400)

    items = spacial_destinations.objects.filter(show_homepage=True)
    tours_country_list = get_tours_country_list()
    first_photo = PMemoryPhoto.objects.filter(memory_id=OuterRef('pk')).order_by('pk').values('pk')[:1]
    memories = PMemories.objects.filter(publish=True).annotate(cover_photo=Subquery(first_photo)).order_by('-id')
    spacialTours = get_spacial_tours()
    paginator = Paginator(memories, 15)
    PageNumber = request.GET.get('page')
    memories = paginator.get_page(PageNumber)
    categories = MemoryCategory.objects.all()
    ch_categories = MemoryCategory.objects.exclude(parentCat=None)
    ch_cat_number = []
    for i in categories:
        ch_cat_number.append(MemoryCategory.objects.filter(parentCat=i).count())
    parent_categories = zip(categories, ch_cat_number)
    
    if memories.number > 1:
        meta_robots = 'NOINDEX,FOLLOW'
    else:
        meta_robots = 'INDEX,FOLLOW'

    context = {
        'Form': form,
        'travel_photo_limit': TRAVEL_PHOTO_LIMIT,
        'travel_photo_bytes': TRAVEL_PHOTO_BYTES,
        'Memories': memories,
        'Sub': SubscribeForm(),
        'pubTours': spacialTours,
        'tour_countries': tours_country_list,
        'spacialDest': items,
        'ch_categories': ch_categories,
        'categories': parent_categories,
        'meta_robots': meta_robots
    }
    return render(request, 'ui/memories.html', context)


@require_safe
def memory_photo(request, id):
    photos = PMemoryPhoto.objects.select_related('memory').only('image', 'memory__publish')
    if not (request.user.is_superuser or hasattr(request.user, 'staff_access')):
        photos = photos.filter(memory__publish=True)
    photo = get_object_or_404(photos, id=id)
    response = HttpResponse(photo.image, content_type='image/webp')
    response['Cache-Control'] = 'public, max-age=300' if photo.memory.publish else 'private, no-store'
    return response


def memoriesSubmit(request, id):
    memories = PMemories.objects.filter(publish=True)
    paginator = Paginator(memories, 15)
    PageNumber = request.GET.get('page')
    memories = paginator.get_page(PageNumber)
    menus = Country.objects.filter(showInMenu=True)
    memo = get_object_or_404(PMemories, id=id, publish=True)
    footer = Footer.objects.all()
    categories = PostCategory.objects.all()
    hotels = Hotel_Data.objects.all()
    hotelcities = []
    for i in hotels:
        hotelcities.append(City.objects.get(Name=i.Hcity))
    hotelcities = City.objects.filter(showInMenu=True)
    hotelcities = list(dict.fromkeys(hotelcities))
    spacialtours = Tour.objects.filter(Feature=True, PubTour=True)
    packages = []
    for i in spacialtours:
        packages.append(Package.objects.filter(TourName=i.id))
    spacialdata = zip(spacialtours, packages)
    forms2 = SubscribeForm()
    if request.method == 'POST':
        forms2 = SubscribeForm(request.POST)
        if forms2.is_valid():
            forms2.save()
            return redirect('/')
    context = {
        'AllCat': categories,
        'Form': PublicMemoriesForm(),
        'Memo': memo,
        'Footer': footer,
        'Sub': forms2,
        'Menus': menus,
        'SpacialData': spacialdata,
        'hmenu': hotelcities,
        'Memories': memories
    }
    return render(request, 'ui/submit-memo.html', context)

@superuser_required(login_url='login')
def MemoriesList(request):
    return render(request, 'tour/memo-list.html')

@superuser_required(login_url='login')
def memoriesCreate(request):
    forms = PMemoriesForm()
    if request.method == 'POST':
        forms = PMemoriesForm(request.POST, request.FILES)
        if forms.is_valid():
            forms.save()
            return redirect('memo-list')
    context = {
        'Form': forms,
    }
    return render(request, 'tour/memo-update.html', context)

@superuser_required(login_url='login')
def memoriesUpdate(request, id):
    memo = PMemories.objects.get(id=id)
    forms = PMemoriesForm(instance=memo)
    if request.method == 'POST':
        forms = PMemoriesForm(request.POST, request.FILES, instance=memo)
        if forms.is_valid():
            forms.save()
            return redirect('memo-list')
    context = {
        'Form': forms,
        'data': memo
    }
    return render(request, 'tour/memo-update.html', context)


@superuser_required(login_url='login')
def memoriesDelete(request, id):
    memo = PMemories.objects.get(id=id)
    memo.delete()
    return redirect('memo-list')

## Memory Category CRUD Functions
@superuser_required(login_url='login')
def CreateMemoryCategory(request):
    forms = CreateMemoryCategoryForm()
    if request.method == 'POST':
        forms = CreateMemoryCategoryForm(request.POST)
        if forms.is_valid():
            forms.save()
            return redirect('memo-category-list')
    context = {
        'form': forms
    }
    return render(request, 'tour/create-memo-category.html', context)

@superuser_required(login_url='login')
def UpdateMemoryCategory(request, id):
    category = MemoryCategory.objects.get(id=id)
    forms = CreateMemoryCategoryForm(instance=category)
    if request.method == 'POST':
        forms = CreateMemoryCategoryForm(request.POST, instance=category)
        if forms.is_valid():
            forms.save()
            return redirect('memo-category-list')
    context = {
        'form': forms
    }
    return render(request, 'tour/create-memo-category.html', context)

@superuser_required(login_url='login')
def DeleteMemoryCategory(request, id):
    category = MemoryCategory.objects.get(id=id)
    category.delete()
    return redirect('memo-category-list')

@superuser_required(login_url='login')
def MemoCategoryList(request):
    return render(request, 'tour/memo-category-list.html')

@superuser_required(login_url='login')
def TourMenuCreate(request):
    form = TourMenuForm()
    if request.method == 'POST':
        form = TourMenuForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('tour-menu-list')
    context = {
        'form': form
    }
    return render(request, 'tour/create-menu.html', context)


@superuser_required(login_url='login')
def TourMenuUpdate(request, id):
    menu = TourMenu.objects.get(id=id)
    form = TourMenuForm(instance=menu)
    if request.method == 'POST':
        form = TourMenuForm(request.POST, instance=menu)
        if form.is_valid():
            form.save()
            return redirect('tour-menu-list')
    context = {
        'form': form
    }
    return render(request, 'tour/create-menu.html', context)


@superuser_required(login_url='login')
def TourMenuDelet(request, id):
    menu = TourMenu.objects.get(id=id)
    menu.delete()
    return redirect('tour-menu-list')


@superuser_required(login_url='login')
def TourMenuList(request):
    menus = TourMenu.objects.all()
    paginator = Paginator(menus, 10)
    pageNumber = request.GET.get('page')
    menus = paginator.get_page(pageNumber)
    context = {
        'Menus': menus
    }
    return render(request, 'tour/menu-list.html', context)

## Custom Tour Category CRUD Functions
@superuser_required(login_url='login')
def CreateTourCategory(request):
    forms = CreateTourCategoryForm()
    if request.method == 'POST':
        forms = CreateTourCategoryForm(request.POST, request.FILES)
        if forms.is_valid():
            forms.save()
            return redirect('list-tour-category')
    context = {
        'form': forms
    }
    return render(request, 'tour/create-tour-category.html', context)

@superuser_required(login_url='login')
def UpdateTourCategory(request, id):
    category = CustomTourCategory.objects.get(id=id)

    if request.method == 'POST':
        form = CreateTourCategoryForm(request.POST, request.FILES, instance=category)

        if form.is_valid():
            category = form.save()

            category.refresh_from_db()

            return redirect('list-tour-category')

    else:
        form = CreateTourCategoryForm(instance=category)

    return render(request, 'tour/create-tour-category.html', {
        'form': form
    })

@superuser_required(login_url='login')
def DeleteTourCategory(request, id):
    category = CustomTourCategory.objects.get(id=id)
    category.delete()
    return redirect('list-tour-category')

@superuser_required(login_url='login')
def ListTourCategory(request):
    return render(request, 'tour/list-tour-category.html')

@superuser_required(login_url='login')
def AboutUsCreate(request):
    forms = AboutUsForm()
    if request.method == 'POST':
        forms = AboutUsForm(request.POST)
        if forms.is_valid():
            forms.save()
            return redirect('dashboard')
    context = {
        'form': forms,
    }
    return render(request, 'tour/create-about.html', context)


@superuser_required(login_url='login')
def AboutUsUpdate(request, id):
    about = AboutUs.objects.get(id=id)
    forms = AboutUsForm(instance=about)
    if request.method == 'POST':
        forms = AboutUsForm(request.POST, instance=about)
        if forms.is_valid():
            forms.save()
            return redirect('dashboard')
    context = {
        'form': forms,
    }
    return render(request, 'tour/create-about.html', context)


@superuser_required(login_url='login')
def ContactUsTextCreate(request):
    forms = ContactUsTextForm()
    if request.method == 'POST':
        forms = ContactUsTextForm(request.POST)
        if forms.is_valid():
            forms.save()
            return redirect('dashboard')
    context = {
        'form': forms,
    }
    return render(request, 'tour/create-contact-us-text.html', context)


@superuser_required(login_url='login')
def ContactUsTextUpdate(request, id):
    text = ContactUsText.objects.get(id=id)
    forms = ContactUsTextForm(instance=text)
    if request.method == 'POST':
        forms = ContactUsTextForm(request.POST, instance=text)
        if forms.is_valid():
            forms.save()
            return redirect('dashboard')
    context = {
        'form': forms,
    }
    return render(request, 'tour/create-contact-us-text.html', context)


@superuser_required(login_url='login')
def CreateSlideShow(request, id):
    slideshow = SlideShow.objects.get(id=id)
    forms = SlideshowCreateForm(instance=slideshow)
    if request.method == 'POST':
        forms = SlideshowCreateForm(request.POST, request.FILES, instance=slideshow)
        if forms.is_valid():
            forms.save()
            return redirect('dashboard')
    context = {
        'form': forms,
        'SlideShow': slideshow
    }
    return render(request, 'tour/slideshow.html', context)


@superuser_required(login_url='login')
def ContactUsInbox(request):
    from django.utils import timezone
    request.session['seen_contact'] = timezone.now().isoformat()
    messages = ContactUs.objects.all()
    paginator = Paginator(messages, 10)
    pageNumber = request.GET.get('page')
    messages = paginator.get_page(pageNumber)
    context = {
        'Messages': messages
    }
    return render(request, 'tour/contact-list.html', context)

@superuser_required(login_url='login')
def message_delete(request, id):
    item = ContactUs.objects.get(id=id)
    item.delete()
    return redirect('messages')


@superuser_required(login_url='login')
def export_contacts_csv(request):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="contact.csv"'

    response.write(u'\ufeff'.encode('utf8'))
    writer = csv.writer(response)
    writer.writerow(['FirstName', 'LastName', 'Mobile'])

    contacts = ContactUs.objects.all().values_list('FirstName', 'LastName', 'Mobile')
    for contact in contacts:
        writer.writerow(contact)

    return response


@superuser_required(login_url='login')
def subscribeList(request):
    sublist = Subscribe.objects.all()
    paginator = Paginator(sublist, 15)
    pagenumber = request.GET.get('page')
    sublist = paginator.get_page(pagenumber)
    context = {
        'List': sublist
    }
    return render(request, 'tour/sub-list.html', context)


@superuser_required(login_url='login')
def subscribeDelete(request, id):
    subitem = Subscribe.objects.get(id=id)
    subitem.delete()
    return redirect('subscribe')


@superuser_required(login_url='login')
def export_numbers_csv(request):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="number.csv"'

    response.write(u'\ufeff'.encode('utf8'))
    writer = csv.writer(response)
    writer.writerow(['Mobile'])

    numbers = Subscribe.objects.all()
    for i in numbers:
        writer.writerow([str(i.Mobile)])
    return response

@superuser_required(login_url='login')
def update_dollar_rate(request):
    if request.method == 'POST':
        rate = request.POST.get('dollar_rate', '').strip()
        if rate.isdigit():
            footer = Footer.objects.first()
            if not footer:
                footer = Footer.objects.create(
                    About='', Address='', Phone='', Email='',
                    instagram='', Linkedin='', Telegram='',
                    Samandehi='', Etehadieh='', PsLaw='',
                    dollar_rate=int(rate)
                )
            else:
                footer.dollar_rate = int(rate)
                footer.save()
    return redirect('dashboard')

@superuser_required(login_url='login')
def tour_interest_list(request):
    from django.utils import timezone
    request.session['seen_interest'] = timezone.now().isoformat()
    interests = TourInterest.objects.order_by('-created_at')
    context = {'interests': interests}
    return render(request, 'admin-dashboard/tour_interest_list.html', context)


@superuser_required(login_url='login')
def delete_tour_interest(request, id):
    TourInterest.objects.filter(id=id).delete()
    return redirect('tour-interest-list')


@superuser_required(login_url='login')
def FooterUpdate(request, id):
    footer = Footer.objects.get(id=id)
    forms = FooterForm(instance=footer)
    if request.method == 'POST':
        forms = FooterForm(request.POST, instance=footer)
        if forms.is_valid():
            forms.save()
            return redirect('dashboard')
    context = {
        'Form': forms
    }
    return render(request, 'tour/footer-conf.html', context)


@superuser_required(login_url='login')
def create_home_faq(request):
    forms = create_faq__home_form()
    if request.method == "POST":
        forms = create_faq__home_form(request.POST)
        if forms.is_valid():
            new_faq = forms.save(commit=False)
            new_faq.save()
            return redirect('create_home_faq')
    all_faqs = faq_home.objects.all()
    context = {
        'forms': forms,
        'all_faqs': all_faqs
    }
    return render(request, 'tour/create_faq_home.html', context)


@superuser_required(login_url='login')
def update_home_faq(request, id):
    up_faq = faq_home.objects.get(id=id)
    forms = create_faq__home_form(instance=up_faq)
    if request.method == "POST":
        forms = create_faq__home_form(request.POST, instance=up_faq)
        if forms.is_valid():
            new_faq = forms.save(commit=False)
            new_faq.save()
            return redirect('create_home_faq')
    all_faqs = faq_home.objects.all()
    context = {
        'forms': forms,
        'all_faqs': all_faqs
    }
    return render(request, 'tour/create_faq_home.html', context)


@superuser_required(login_url='login')
def delete_home_faq(request, id):
    up_faq = faq_home.objects.get(id=id)
    up_faq.delete()
    return redirect('create_home_faq')

@superuser_required(login_url='login')
def add_trip_plan(request, id):
    tour = Tour.objects.get(id=id)
    forms = TripPlan_form()
    if request.method == 'POST':
        forms = TripPlan_form(request.POST, request.FILES)
        if forms.is_valid():
            item = forms.save(commit=False)
            item.tour = tour
            item.save()
            return redirect('add_trip_plan', tour.id)
    context = {
        'Tour': tour,
        'forms': forms
    }
    return render(request, 'tour/add-trip-plan.html', context)


@superuser_required(login_url='login')
def update_trip_plan(request, id):
    plan = TripPlan.objects.get(id=id)
    tour = Tour.objects.get(id=plan.tour.id)
    forms = TripPlan_form(instance=plan)
    if request.method == 'POST':
        forms = TripPlan_form(request.POST,request.FILES, instance=plan)
        if forms.is_valid():
            forms.save()
            return redirect('add_trip_plan', tour.id)
    context = {
        'Tour': tour,
        'plan': plan,
        'forms': forms
    }
    return render(request, 'tour/add-trip-plan.html', context)

@superuser_required(login_url='login')
def delete_trip_plan(request, id):
    plan = TripPlan.objects.get(id=id)
    tour = plan.tour
    plan.delete()
    return redirect('add_trip_plan', tour.id)

@superuser_required(login_url='login')
def add_city_to_spacial(request, id):
    city = City.objects.get(id=id)
    spaial_city = spacial_destinations.objects.filter(city=city)
    if len(spaial_city):
        return redirect('update_city_to_spacial', spaial_city[0].id)
    forms = spacial_form()
    if request.method == "POST":
        forms = spacial_form(request.POST, request.FILES)
        if forms.is_valid():
            new_item = forms.save(commit=False)
            new_item.city = city
            new_item.save()
            return redirect('city_list')
    context = {
        'forms': forms,
        'city': city
    }
    return render(request, 'tour/spacial-city.html', context)

@superuser_required(login_url='login')
def update_city_to_spacial(request, id):
    item = spacial_destinations.objects.get(id=id)
    forms = spacial_form(instance=item)
    if request.method == "POST":
        forms = spacial_form(request.POST, request.FILES, instance=item)
        if forms.is_valid():
           forms.save()
           return redirect('city_list')
    context = {
        'forms': forms,
        'item': item
    }
    return render(request, 'tour/spacial-city.html', context)


@superuser_required(login_url='login')
def delete_city_to_spacial(request, id):
    item = spacial_destinations.objects.get(id=id)
    item.delete()
    return redirect('spacial_destinations_list')

@superuser_required(login_url='login')
def spacial_destinations_list(request):
    items = spacial_destinations.objects.all()
    context = {
        'items': items
    }
    return render(request, 'tour/spacial-list.html', context)

@superuser_required(login_url='login')
def add_country_to_spacial(request, id):
    country = Country.objects.get(id=id)
    spaial_country = spacial_destinations.objects.filter(country=country)
    if len(spaial_country) > 0 :
        return redirect('update_city_to_spacial', spaial_country[0].id)
    forms = spacial_form()
    if request.method == "POST":
        forms = spacial_form(request.POST, request.FILES)
        if forms.is_valid():
            new_item = forms.save(commit=False)
            new_item.country = country
            new_item.save()
            return redirect('country_list')
    context = {
        'forms': forms
    }
    return render(request, 'tour/spacial-city.html', context)

@superuser_required(login_url='login')
def tour_review_list(request):
    reviews = TourReview.objects.select_related('country')
    return render(request, 'admin-dashboard/tour-review-list.html',
                  {'reviews': reviews})


@superuser_required(login_url='login')
def tour_review_create(request):
    forms = TourReviewForm()
    if request.method == 'POST':
        forms = TourReviewForm(request.POST)
        if forms.is_valid():
            forms.save()
            cache.clear()
            return redirect('tour-review-list')
    return render(request, 'tour/tour-review-form.html',
                  {'form': forms, 'is_new': True})


@superuser_required(login_url='login')
def tour_review_update(request, id):
    review = TourReview.objects.get(id=id)
    forms = TourReviewForm(instance=review)
    if request.method == 'POST':
        forms = TourReviewForm(request.POST, instance=review)
        if forms.is_valid():
            forms.save()
            cache.clear()
            return redirect('tour-review-list')
    return render(request, 'tour/tour-review-form.html',
                  {'form': forms, 'is_new': False, 'review': review})


@superuser_required(login_url='login')
def tour_review_delete(request, id):
    TourReview.objects.filter(id=id).delete()
    cache.clear()
    return redirect('tour-review-list')




@superuser_required(login_url='login')
def tour_review_fetch_google(request):
    """نظرهای گوگل مپ را از سمت سرور می‌خواند و ثبت می‌کند.

    اگر خود سرور به گوگل نرسد (فیلترینگ)، همان تنظیمات به مرورگرِ مدیر
    برگردانده می‌شود تا درخواست از آنجا فرستاده شود.
    """
    from django.http import JsonResponse
    from tour.google_reviews import GoogleReviewsError, sync_from_google, _config
    from theme.models import index_page

    if request.method != 'POST':
        return JsonResponse({'ok': False, 'error': 'فقط POST'}, status=405)

    setting = index_page.objects.first()
    if setting is None:
        return JsonResponse({'ok': False,
                             'error': 'تنظیمات قالب هنوز ساخته نشده است.'})
    try:
        result = sync_from_google(setting)
    except GoogleReviewsError as exc:
        data = {'ok': False, 'error': exc.message, 'network': exc.network}
        if exc.network:
            # مسیر جایگزین: درخواست از مرورگر خودِ مدیر
            try:
                place_id, api_key, _proxy = _config(setting)
                data['place_id'] = place_id
                data['api_key'] = api_key
            except GoogleReviewsError:
                data['network'] = False
        return JsonResponse(data)

    cache.clear()
    return JsonResponse({'ok': True, 'created': result['created'],
                         'updated': result['updated'],
                         'skipped': result['skipped'],
                         'fetched': result['fetched'],
                         'place': result['place'],
                         'rating': result['rating'],
                         'total_ratings': result['total_ratings']})


@superuser_required(login_url='login')
def tour_review_import_google(request):
    """پاسخ گوگل را که مرورگر گرفته تحویل می‌گیرد و ثبت می‌کند."""
    import json as _json

    from django.http import JsonResponse
    from tour.google_reviews import import_reviews, normalize

    if request.method != 'POST':
        return JsonResponse({'ok': False, 'error': 'فقط POST'}, status=405)
    try:
        payload = _json.loads(request.body.decode('utf-8') or '{}')
    except ValueError:
        return JsonResponse({'ok': False, 'error': 'داده‌ی ارسالی خراب بود.'})

    rows = normalize(payload)
    if not rows:
        return JsonResponse({'ok': False,
                             'error': 'گوگل برای این مکان نظری برنگرداند.'})
    result = import_reviews(rows)
    cache.clear()
    return JsonResponse({'ok': True, 'created': result['created'],
                         'updated': result['updated'],
                         'skipped': result['skipped'],
                         'fetched': len(rows),
                         'place': (payload.get('displayName') or {}).get('text', ''),
                         'rating': payload.get('rating'),
                         'total_ratings': payload.get('userRatingCount')})
