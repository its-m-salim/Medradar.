from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from accounts.models import User


class City(models.Model):
    name = models.CharField(max_length=100, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name




class Pharmacy(models.Model):
    owner = models.ForeignKey(User, on_delete= models.CASCADE, related_name="pharmacy",
        limit_choices_to={
            "groups__name": "pharmacist"
        }                          
    )

    name = models.CharField(max_length=150)
    city = models.ForeignKey(City, on_delete= models.PROTECT, related_name="pharmacies")
    address = models.CharField(max_length=250)
    phone = models.CharField(max_length=200)
    working_hours = models.CharField(max_length=100)
    is_verified = models.BooleanField(default=False)
    about = models.TextField(blank=True, null=True)
    logo = models.ImageField(upload_to='pharmacy_logos/', blank = True, null = True)
    created_at = models.DateTimeField(auto_now_add = True)
    latitude = models.DecimalField(
            max_digits=9,
            decimal_places=6,
            null=True,
            blank=True,
            validators=[MinValueValidator(-90), MaxValueValidator(90)],
    )
    longitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
        validators=[MinValueValidator(-180), MaxValueValidator(180)],
    )

    class Meta:
        permissions = [
            ("verify_pharmacy", "Can verify pharmacies"),
        ]
    


class Medicine(models.Model):
    FORMS = [
        ("tablet", "Таблетки"),
        ("capsule", "Капсулы"),
        ("syrup", "Сироп"),
        ("drops", "Капли"),
        ("ointment", "Мазь"),
        ("injection", "Инъекции"),
        ("other", "Другое"),
    ]
    name = models.CharField(max_length=150)
    active_substance = models.CharField(max_length=200)
    form = models.CharField(max_length=20, choices=FORMS)
    dosage = models.CharField(max_length=50, blank=True)
    manufacturer = models.CharField(max_length = 100, blank = True)
    needs_prescription = models.BooleanField(default = False)
    image = models.ImageField(upload_to = "medicines/", blank = True, null = True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields= ['name', 'form', 'dosage'],
                name = "unique_medicine_name_form_dosage"
            )
        ]

    def __str__(self):
        return f'{self.name} {self.dosage}'






class Stock(models.Model):
    pharmacy = models.ForeignKey(Pharmacy, on_delete=models.CASCADE, related_name='stocks')
    medicine = models.ForeignKey(Medicine, on_delete= models.PROTECT, related_name="stocks")
    price = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["medicine__name"]
        permissions = [
            ("refresh_stock", "Can refresh stock information"),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["pharmacy", "medicine"],
                name="unique_medicine_in_pharmacy"
            )
        ]

    def __str__(self):
        return f'{self.medicine} - {self.pharmacy}'
