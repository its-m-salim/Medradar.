from django.contrib import admin

from .models import City, Pharmacy, Medicine, Stock


@admin.register(City)
class CityAdmin(admin.ModelAdmin):
    search_fields = ('name',)


@admin.register(Pharmacy)
class PharmacyAdmin(admin.ModelAdmin):
    list_display = ('name', 'city', 'owner', 'is_verified', 'created_at')
    list_filter = ('is_verified', 'city')
    search_fields = ('name', 'address')
    actions = ['verify_pharmacies']

    @admin.action(description='Подтвердить выбранные аптеки')
    def verify_pharmacies(self, request, queryset):
        count = queryset.update(is_verified=True)
        self.message_user(request, f'Подтверждено аптек: {count}')


@admin.register(Medicine)
class MedicineAdmin(admin.ModelAdmin):
    list_display = ('name', 'form', 'dosage', 'active_substance', 'needs_prescription')
    list_filter = ('form', 'needs_prescription')
    search_fields = ('name', 'active_substance')


@admin.register(Stock)
class StockAdmin(admin.ModelAdmin):
    list_display = ('medicine', 'pharmacy', 'price', 'quantity', 'updated_at')
    list_filter = ('pharmacy',)
    search_fields = ('medicine__name',)
