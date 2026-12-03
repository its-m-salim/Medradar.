from django.shortcuts import render, redirect, get_object_or_404
from accounts.views import is_pharmacist, get_home_url
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import*
from django.core.paginator import Paginator
from .forms import*
from datetime import timedelta
from django.db import transaction
from accounts.decorators import *
from django.db.models import Q
from django.db.models import BooleanField, Case, Count, Max, Min, Prefetch, Q, Value, When
from django.utils import timezone
from django.views.decorators.http import require_POST


def _map_url(pharmacy):
    if pharmacy.latitude is None or pharmacy.longitude is None:
        return None

    return (
        "https://www.openstreetmap.org/?mlat={0}&mlon={1}"
        "#map=16/{0}/{1}"
    ).format(pharmacy.latitude, pharmacy.longitude)



@login_required
def pharmacy_home(request):
    pharmacy = Pharmacy.objects.filter(owner = request.user).first()
    if pharmacy is None:
        return redirect("pharmacies:create_pharmacy")
    return render( request, "pharmacies/pharmacy.html", {"pharmacy": pharmacy, "map_url": _map_url(pharmacy)})


@permission_required_with_message("pharmacies.add_pharmacy", role="pharmacist")
def create_pharmacy(request):

    if Pharmacy.objects.filter(owner = request.user).exists():
        return redirect('pharmacies:pharmacy_home')

    if request.method == 'POST':
        form = PharmacyForm(request.POST, request.FILES)

        if form.is_valid():
            pharmacy = form.save(commit = False)
            pharmacy.owner = request.user
            pharmacy.save()

            messages.success(request, "Аптека успешно создана")
            return redirect('pharmacies:pharmacy_home')
    else:
        form = PharmacyForm()

    return render(request, "pharmacies/create_pharmacy.html", {"form": form})


@permission_required_with_message("pharmacies.add_stock", role = "pharmacist")
def add_stock(request):
    pharmacy = Pharmacy.objects.filter(owner = request.user, is_verified = True).first()

    if pharmacy is None:
        messages.error(request, "Аптека должна быть создана и подтверждена менеджером")
        return redirect("pharmacies:pharmacy_home")

    query = ""
    medicines = Medicine.objects.none()
    selected_medicine = None
    existing_stock = None
    form = StockAddForm()

    if request.method == "POST":
        action = request.POST.get("action")
        query = request.POST.get("q", "").strip()

        if action in ("search", "select"):
            if query:
                medicines = Medicine.objects.filter( Q(name__icontains = query) | Q(active_substance__icontains = query)).order_by("name")

            if action == "select":
                selected_medicine = Medicine.objects.filter( pk = request.POST.get("medicine_id")).first()

                if selected_medicine is None:
                    messages.error(request, "Лекарство не найдено")
                else:
                    existing_stock = Stock.objects.filter( pharmacy = pharmacy, medicine = selected_medicine).first()
                    
                    form = StockAddForm(initial = {"medicine": selected_medicine.pk})

        elif action == "add":
            form = StockAddForm(request.POST)
            if form.is_valid():
                selected_medicine = form.cleaned_data["medicine"]
                existing_stock = Stock.objects.filter( pharmacy = pharmacy, medicine = selected_medicine).first()

                if existing_stock:
                    messages.info(request, "Это лекарство уже есть в вашей аптеке")
                    return redirect("pharmacies:edit_stock", stock_id = existing_stock.pk)

                stock = form.save(commit=False)
                stock.pharmacy = pharmacy
                stock.save()
                messages.success(request, "Остаток добавлен")
                return redirect("pharmacies:stock_list")

            selected_medicine = Medicine.objects.filter(pk = request.POST.get("medicine")).first()

            if query:
                medicines = Medicine.objects.filter( Q(name__icontains=query) | Q(active_substance__icontains=query)).order_by("name")


    context = {
        "form": form,
        "medicines": medicines,
        "query": query,
        "selected_medicine": selected_medicine,
        "existing_stock": existing_stock,
        "pharmacy": pharmacy,
    }
    return render(request,  "pharmacies/stock_form.html", context)





@permission_required_with_message("pharmacies.change_pharmacy", role = "pharmacist")
def edit_pharmacy(request):
    pharmacy = get_object_or_404(Pharmacy, owner=request.user)

    if request.method == "POST":
        form = PharmacyForm(request.POST, request.FILES, instance=pharmacy)
        if form.is_valid():
            form.save()
            messages.success(request, "Данные аптеки сохранены")
            return redirect("pharmacies:pharmacy_home")
    else:
        form = PharmacyForm(instance=pharmacy)

    return render(request, "pharmacies/create_pharmacy.html", {"form": form, "pharmacy": pharmacy})


@permission_required_with_message("pharmacies.view_stock", role = "pharmacist")
def stock_list(request):
    pharmacy = get_object_or_404(Pharmacy, owner = request.user, is_verified = True)
    stocks = Stock.objects.filter(pharmacy = pharmacy).select_related("medicine")
    return render( request, "pharmacies/stock_list.html",  {"pharmacy": pharmacy, "stocks": stocks})




@permission_required_with_message("pharmacies.change_stock", role = "pharmacist")
def edit_stock(request, stock_id):
    stock = get_object_or_404( Stock, pk = stock_id, pharmacy__owner = request.user, pharmacy__is_verified = True)

    if request.method == "POST":
        form = StockForm(request.POST, instance = stock)
        if form.is_valid():
            form.save()
            messages.success(request, "Остаток обновлён")
            return redirect("pharmacies:stock_list")
    else:
        form = StockForm(instance=stock)

    context = {
        "form": form,
        "stock": stock,
        "selected_medicine": stock.medicine,
    }

    return render(request, "pharmacies/stock_form.html", context)



@permission_required_with_message("pharmacies.delete_stock", role = "pharmacist")
def delete_stock(request, stock_id):
    if request.method == "POST":
        stock = get_object_or_404( Stock, pk =stock_id, pharmacy__owner = request.user, pharmacy__is_verified = True)
    
        if stock.reservations.exists():
            stock.quantity = 0
            stock.save(update_fields = ("quantity", "updated_at"))
            messages.info(request, "Позиция с бронями сохранена, остаток обнулён")
        else:
            stock.delete()
            messages.success(request, "Остаток удалён")

    return redirect("pharmacies:stock_list")



def medicine_detail(request, medicine_id):
    stale_before = timezone.now() - timedelta(days=3)

    stock_query = Stock.objects.filter( pharmacy__is_verified=True).select_related("pharmacy", "pharmacy__city").annotate(
        is_stale=Case(
            When(updated_at__lt = stale_before, then=Value(True)),
            default = Value(False),
            output_field = BooleanField(),
        )
    ).order_by("price")


    medicine = get_object_or_404( Medicine.objects.prefetch_related( Prefetch("stocks", queryset=stock_query)), pk = medicine_id)
    return render(request, "pharmacies/medicine_detail.html", {"medicine": medicine, "stocks": medicine.stocks.all()} )



@permission_required_with_message("pharmacies.refresh_stock", role="pharmacist")
@require_POST
def refresh_stock(request, stock_id):
    stock = get_object_or_404( Stock, pk = stock_id, pharmacy__owner = request.user, pharmacy__is_verified=True)
    stock.save(update_fields=("updated_at",))
    messages.success(request, "Актуальность остатка подтверждена")
    return redirect("pharmacies:stock_list")




def medicine_search(request):
    query = request.GET.get("q", "").strip()
    city_id = request.GET.get("city", "")
    sort = request.GET.get("sort", "price")
    only_available = request.GET.get("only_available", "1") == "1"

    match = Q(stocks__pharmacy__is_verified = True)

    if city_id.isdigit():
        match &= Q(stocks__pharmacy__city_id = city_id)
    if only_available:
        match &= Q(stocks__quantity__gt = 0)



    medicines = Medicine.objects.annotate(
        min_price=Min("stocks__price", filter = match),
        pharmacy_count=Count("stocks__pharmacy", filter = match, distinct = True),
        freshest_update=Max("stocks__updated_at", filter = match),
    ).filter(pharmacy_count__gt=0)

    if query:
        medicines = medicines.filter(
            Q(name__icontains=query) | Q(active_substance__icontains=query)
        )

    if sort == "freshness":
        medicines = medicines.order_by("-freshest_update", "name")
    else:
        medicines = medicines.order_by("min_price", "name")

    page_obj = Paginator(medicines, 10).get_page(request.GET.get("page"))
    params = request.GET.copy()
    params.pop("page", None)


    context = {
        "page_obj": page_obj,
        "medicines": page_obj.object_list,
        "cities": City.objects.order_by("name"),
        "query": query,
        "city_id": city_id,
        "sort": sort,
        "only_available": only_available,
        "querystring": params.urlencode(),
        "search_submitted": bool(request.GET),
        "search_suggestions": Medicine.objects.order_by("name"),
    }
    return render(request, "search.html", context)