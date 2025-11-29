from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import (
    User, Tenant, Supplier, Product, InventoryItem,
    StockProject, StockProjectLineItem, SaleTransaction,
    SaleLineItem, EndOfDayReport
)

@admin.register(Tenant)
class TenantAdmin(admin.ModelAdmin):
    list_display = ('business_name', 'name', 'is_active', 'created_at')
    list_filter = ('is_active', 'created_at')
    search_fields = ('business_name', 'name')
    readonly_fields = ('created_at',)
    fieldsets = (
        ('Business Information', {
            'fields': ('business_name', 'name')
        }),
        ('Status', {
            'fields': ('is_active', 'created_at')
        }),
    )

@admin.register(User)
class UserAdmin(BaseUserAdmin):
    fieldsets = BaseUserAdmin.fieldsets + (
        ('POS Information', {'fields': ('role', 'tenant')}),
    )
    list_display = ('username', 'email', 'role', 'tenant', 'is_staff')
    list_filter = ('role', 'tenant', 'is_staff')
    search_fields = ('username', 'email', 'tenant__business_name')

@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ('name', 'tenant', 'contact_person', 'phone', 'email', 'created_at')
    list_filter = ('tenant', 'created_at')
    search_fields = ('name', 'contact_person', 'email', 'phone')
    readonly_fields = ('created_at',)
    fieldsets = (
        ('Supplier Information', {
            'fields': ('tenant', 'name', 'contact_person')
        }),
        ('Contact Details', {
            'fields': ('phone', 'email', 'address')
        }),
        ('Metadata', {
            'fields': ('created_at',)
        }),
    )

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('description', 'tenant', 'category', 'unit_cost', 'selling_price', 'is_active', 'created_at')
    list_filter = ('tenant', 'category', 'is_active', 'created_at')
    search_fields = ('description', 'tenant__business_name')
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        ('Product Information', {
            'fields': ('tenant', 'description', 'category', 'image')
        }),
        ('Pricing', {
            'fields': ('unit_cost', 'selling_price')
        }),
        ('Status', {
            'fields': ('is_active',)
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at')
        }),
    )

@admin.register(InventoryItem)
class InventoryItemAdmin(admin.ModelAdmin):
    list_display = ('product', 'tenant', 'quantity_on_hand', 'total_value')
    list_filter = ('tenant', 'quantity_on_hand')
    search_fields = ('product__description', 'tenant__business_name')
    readonly_fields = ('tenant', 'product', 'total_value')
    
    def has_add_permission(self, request):
        return False
    
    def has_delete_permission(self, request, obj=None):
        return False

class StockProjectLineItemInline(admin.TabularInline):
    model = StockProjectLineItem
    extra = 1
    fields = ('product', 'quantity_received')

@admin.register(StockProject)
class StockProjectAdmin(admin.ModelAdmin):
    list_display = ('id', 'tenant', 'supplier', 'status', 'created_by', 'created_at')
    list_filter = ('tenant', 'status', 'created_at')
    search_fields = ('supplier__name', 'tenant__business_name')
    readonly_fields = ('created_at', 'accepted_at')
    inlines = [StockProjectLineItemInline]
    fieldsets = (
        ('Project Information', {
            'fields': ('tenant', 'supplier', 'status')
        }),
        ('Created', {
            'fields': ('created_by', 'created_at')
        }),
        ('Accepted', {
            'fields': ('accepted_by', 'accepted_at')
        }),
        ('Notes', {
            'fields': ('notes',)
        }),
    )

class SaleLineItemInline(admin.TabularInline):
    model = SaleLineItem
    extra = 0
    readonly_fields = ('product', 'quantity_sold', 'unit_price', 'line_total')
    can_delete = False
    
    def has_add_permission(self, request, obj=None):
        return False

@admin.register(SaleTransaction)
class SaleTransactionAdmin(admin.ModelAdmin):
    list_display = ('id', 'tenant', 'cashier', 'total_amount', 'cash_tendered', 'change_given', 'timestamp')
    list_filter = ('tenant', 'timestamp')
    search_fields = ('cashier__username', 'tenant__business_name')
    readonly_fields = ('timestamp', 'total_amount', 'cash_tendered', 'change_given', 'cashier', 'tenant')
    inlines = [SaleLineItemInline]
    fieldsets = (
        ('Transaction Information', {
            'fields': ('tenant', 'cashier', 'timestamp')
        }),
        ('Payment Details', {
            'fields': ('total_amount', 'cash_tendered', 'change_given')
        }),
    )
    
    def has_add_permission(self, request):
        return False
    
    def has_delete_permission(self, request, obj=None):
        return False

@admin.register(EndOfDayReport)
class EndOfDayReportAdmin(admin.ModelAdmin):
    list_display = ('report_date', 'tenant', 'total_sales_amount', 'total_transactions', 'status', 'submitted_at')
    list_filter = ('tenant', 'status', 'report_date')
    search_fields = ('tenant__business_name',)
    readonly_fields = ('submitted_at', 'accepted_at')
    fieldsets = (
        ('Report Information', {
            'fields': ('tenant', 'report_date', 'status')
        }),
        ('Sales Summary', {
            'fields': ('total_sales_amount', 'total_transactions', 'grocery_sales', 'beverages_sales')
        }),
        ('Submitted', {
            'fields': ('submitted_by', 'submitted_at')
        }),
        ('Accepted', {
            'fields': ('accepted_by', 'accepted_at')
        }),
        ('Notes', {
            'fields': ('notes',)
        }),
    )