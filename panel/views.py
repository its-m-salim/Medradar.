from django.shortcuts import render

from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import ProtectedError, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.decorators import permission_required_with_message
from pharmacies.forms import MedicineForm
from pharmacies.models import Medicine, Pharmacy



@permission_required_with_message("pharmacies.view_medicine", role="manager")
def dashboard(request):
    context = {
        "unverified_count": Pharmacy.objects.filter(is_verified = False).count(),
        "medicine_count": Medicine.objects.count(),
    }
    return render(request, "panel/dashboard.html", context)




@permission_required_with_message("pharmacies.view_medicine", role = "manager")
def medicine_list(request):
    query = request.GET.get("q", "").strip()
    medicines = Medicine.objects.all()

    
    if query:
        medicines = medicines.filter(
            Q(name__icontains = query)| Q(active_substance__icontains = query)
        )

    page_obj = Paginator(medicines, 10).get_page(request.GET.get("page"))

    context = {
        "page_obj": page_obj,
        "medicines": page_obj.object_list,
        "query": query,
    }

    return render( request,  "panel/medicine_list.html", context)


def _medicine_form(request, medicine=None):
    if request.method == "POST":
        form = MedicineForm(request.POST, request.FILES, instance=medicine)
        if form.is_valid():
            form.save()
            messages.success(request, "Лекарство сохранено")
            return redirect("panel:medicine_list")
    else:
        form = MedicineForm(instance=medicine)

    return render( request, "panel/medicine_form.html", {"form": form, "medicine": medicine})



@permission_required_with_message("pharmacies.add_medicine", role="manager")
def medicine_add(request):
    return _medicine_form(request)


@permission_required_with_message('pharmacies.change_medicine', role = 'manager')
def medicine_edit(request, medicine_id):
    medicine = get_object_or_404(Medicine, pk =medicine_id)

    return _medicine_form(request, medicine)



@permission_required_with_message("pharmacies.delete_medicine", role = "manager")
@require_POST
def medicine_delete(request, medicine_id):
    medicine = get_object_or_404(Medicine, pk = medicine_id)
    try:
        medicine.delete()

    except ProtectedError:
        messages.error(request, "Нельзя удалить лекарство: оно есть в остатках аптек")
    else:
        messages.success(request, "Лекарство удалено")

    return redirect("panel:medicine_list")




@permission_required_with_message("pharmacies.view_pharmacy", role="manager")
def pharmacy_list(request):
    pharmacies = Pharmacy.objects.select_related("city", "owner").order_by( "is_verified", "-created_at")
    
    return render( request, "panel/pharmacy_list.html", {"pharmacies": pharmacies})


@permission_required_with_message("pharmacies.verify_pharmacy", role="manager")
@require_POST
def verify_pharmacy(request, pharmacy_id):

    pharmacy = get_object_or_404(Pharmacy, pk = pharmacy_id)
    if pharmacy.is_verified:
        messages.info(request, "Эта аптека уже подтверждена")
    else:
        pharmacy.is_verified = True
        pharmacy.save()
        messages.success(request, "Аптека подтверждена")

    return redirect("panel:pharmacy_list")
