from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.validators import MinValueValidator
from decimal import Decimal

class User(AbstractUser):
    ROLE_CHOICES = [('owner', 'Owner'), ('cashier', 'Cashier')]
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='cashier')
    tenant = models.ForeignKey('Tenant', on_delete=models.CASCADE, related_name='users', null=True)

class Tenant(models.Model):
    name = models.CharField(max_length=200)
    business_name = models.CharField(max_length=200)
    created_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)
    def __str__(self):
        return self.business_name

class Supplier(models.Model):
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name='suppliers')
    name = models.CharField(max_length=200)
    contact_person = models.CharField(max_length=200, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ['name']
    def __str__(self):
        return self.name

class Product(models.Model):
    CATEGORY_CHOICES = [('grocery', 'Grocery'), ('beverages', 'Beverages')]
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name='products')
    image = models.ImageField(upload_to='products/', blank=True, null=True)
    description = models.CharField(max_length=200)
    unit_cost = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal('0.01'))])
    selling_price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal('0.01'))])
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        ordering = ['description']
    def __str__(self):
        return self.description

class InventoryItem(models.Model):
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name='inventory')
    product = models.OneToOneField(Product, on_delete=models.CASCADE, related_name='inventory')
    quantity_on_hand = models.DecimalField(max_digits=10, decimal_places=2, default=0, validators=[MinValueValidator(Decimal('0'))])
    class Meta:
        ordering = ['product__description']
    @property
    def total_value(self):
        return self.quantity_on_hand * self.product.unit_cost
    def __str__(self):
        return f"{self.product.description} - {self.quantity_on_hand} units"

class StockProject(models.Model):
    STATUS_CHOICES = [('pending', 'Pending'), ('accepted', 'Accepted')]
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name='stock_projects')
    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT, related_name='stock_projects')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='created_stock_projects')
    created_at = models.DateTimeField(auto_now_add=True)
    accepted_by = models.ForeignKey(User, on_delete=models.PROTECT, null=True, blank=True, related_name='accepted_stock_projects')
    accepted_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True)
    class Meta:
        ordering = ['-created_at']
    def __str__(self):
        return f"Stock Project #{self.id} - {self.supplier.name} ({self.status})"

class StockProjectLineItem(models.Model):
    stock_project = models.ForeignKey(StockProject, on_delete=models.CASCADE, related_name='line_items')
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity_received = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal('0.01'))])
    def __str__(self):
        return f"{self.product.description} - {self.quantity_received}"

class SaleTransaction(models.Model):
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name='sales')
    cashier = models.ForeignKey(User, on_delete=models.PROTECT, related_name='sales')
    timestamp = models.DateTimeField(auto_now_add=True)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal('0'))])
    cash_tendered = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal('0'))])
    change_given = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    class Meta:
        ordering = ['-timestamp']
    def __str__(self):
        return f"Sale #{self.id} - ${self.total_amount}"

class SaleLineItem(models.Model):
    sale_transaction = models.ForeignKey(SaleTransaction, on_delete=models.CASCADE, related_name='line_items')
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity_sold = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal('0.01'))])
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    line_total = models.DecimalField(max_digits=10, decimal_places=2)
    def __str__(self):
        return f"{self.product.description} × {self.quantity_sold}"

class EndOfDayReport(models.Model):
    STATUS_CHOICES = [('submitted', 'Submitted'), ('accepted', 'Accepted'), ('rejected', 'Rejected')]
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name='eod_reports')
    report_date = models.DateField()
    total_sales_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total_transactions = models.IntegerField(default=0)
    grocery_sales = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    beverages_sales = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='submitted')
    submitted_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='submitted_reports')
    submitted_at = models.DateTimeField(auto_now_add=True)
    accepted_by = models.ForeignKey(User, on_delete=models.PROTECT, null=True, blank=True, related_name='accepted_reports')
    accepted_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True)
    class Meta:
        ordering = ['-report_date']
        unique_together = ['tenant', 'report_date']
    def __str__(self):
        return f"EOD Report - {self.report_date} ({self.status})"
