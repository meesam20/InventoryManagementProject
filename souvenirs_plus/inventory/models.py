from django.db import models
from django.core.exceptions import ValidationError
from django.contrib.auth import get_user_model
from django.db.models import Q

User = get_user_model()

class TimeStamped(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        abstract = True

class Category(TimeStamped):
    name = models.CharField(max_length=100, unique=True)
    def __str__(self):
        return self.name

class Supplier(TimeStamped):
    name = models.CharField(max_length=150, unique=True)
    contact = models.CharField(max_length=150, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=50, blank=True)
    def __str__(self):
        return self.name

class Product(TimeStamped):
    name = models.CharField(max_length=200)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name='products')
    supplier = models.ForeignKey(Supplier, on_delete=models.SET_NULL, null=True, blank=True, related_name='products')
    quantity = models.PositiveIntegerField(default=0)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2, help_text="Selling price")

    class Meta:
        unique_together = [('name', 'category')]
        constraints = [
            models.CheckConstraint(check=Q(quantity__gte=0), name='quantity_nonnegative'),
        ]

    def clean(self):
        if self.quantity < 0:
            raise ValidationError("Quantity cannot be negative.")

    def __str__(self):
        return f"{self.name} ({self.category})"

class Purchase(TimeStamped):
    """Stock coming in from supplier"""
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='purchases')
    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT, related_name='purchases')
    quantity = models.PositiveIntegerField()
    unit_cost = models.DecimalField(max_digits=10, decimal_places=2)
    purchased_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)

    def __str__(self):
        return f"Purchase {self.product} x{self.quantity}"

class Sale(TimeStamped):
    """Stock going out (sold)"""
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='sales')
    quantity = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    sold_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)

    def __str__(self):
        return f"Sale {self.product} x{self.quantity}"
