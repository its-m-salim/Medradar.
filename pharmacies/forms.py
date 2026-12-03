from django import forms
from decimal import Decimal
from .models import *



class PharmacyForm(forms.ModelForm):
    class Meta:
        model = Pharmacy
        fields = (
            "name",
            "city",
            "address",
            "phone",
            "working_hours",
            "about",
            "logo",
            "latitude",
            "longitude",
        )

        widgets = {
            "name": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Название аптеки",
            }),
            "city": forms.Select(attrs={"class": "form-select"}),
            "address": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Адрес аптеки",
            }),
            "phone": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "+992XXXXXXXXX",
            }),
            "working_hours": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Например, 08:00–22:00",
            }),
            "about": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 4,
                "placeholder": "Кратко расскажите об аптеке",
            }),
            "logo": forms.ClearableFileInput(attrs={"class": "form-control"}),
        }

    def clean(self):
        cleaned_data = super().clean()
        latitude = cleaned_data.get("latitude")
        longitude = cleaned_data.get("longitude")

        if (latitude is None) != (longitude is None):
            self.add_error("latitude", "Укажите обе координаты или оставьте оба поля пустыми")

        return cleaned_data



class MedicineForm(forms.ModelForm):
    class Meta:
        model = Medicine
        fields = (
            "name",
            "active_substance",
            "form",
            "dosage",
            "manufacturer",
            "needs_prescription",
            "image",
        )

    def clean(self):
        cleaned_data = super().clean()
        name = cleaned_data.get("name", "").strip()
        form = cleaned_data.get("form")
        dosage = cleaned_data.get("dosage", "").strip()

        duplicate = Medicine.objects.filter(
            name__iexact=name,
            form=form,
            dosage__iexact=dosage,
        )
        if self.instance.pk:
            duplicate = duplicate.exclude(pk = self.instance.pk)
        if duplicate.exists():
            self.add_error("name",  "Лекарство с таким названием, формой и дозировкой уже есть")

        return cleaned_data


class StockForm(forms.ModelForm):
    class Meta:
        model = Stock
        fields = ("price", "quantity")

    price = forms.DecimalField(
        label="Цена, TJS",
        max_digits=10,
        decimal_places=2,
        min_value=Decimal("0.01"),
        max_value=Decimal("1000000"),
    )
    quantity = forms.IntegerField(
        label="Количество",
        min_value=0,
        max_value=100000,
    )


class StockAddForm(StockForm):
    medicine = forms.ModelChoiceField(
        queryset=Medicine.objects.all(), widget = forms.HiddenInput())

    class Meta(StockForm.Meta):
        fields = ("medicine", "price", "quantity")
