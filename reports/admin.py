
# reports/admin.py
from django.contrib import admin
from .models import SalesJournal, SalesJournalLineItem


class SalesJournalLineItemInline(admin.TabularInline):
    model = SalesJournalLineItem
    extra = 0
    readonly_fields = (
        'product', 'total_quantity_sold', 'unit_cost', 'unit_selling_price',
        'total_sales_amount', 'total_cost_amount', 'gross_profit', 'transaction_count'
    )
    can_delete = False
    
    def has_add_permission(self, request, obj=None):
        return False


@admin.register(SalesJournal)
class SalesJournalAdmin(admin.ModelAdmin):
    list_display = (
        'journal_date', 'tenant', 'total_sales_amount', 'total_cost_of_goods',
        'gross_profit', 'total_transactions', 'posted_by', 'posted_at'
    )
    list_filter = ('tenant', 'journal_date', 'posted_at')
    search_fields = ('tenant__business_name', 'eod_report__id')
    readonly_fields = (
        'tenant', 'eod_report', 'journal_date', 'total_sales_amount',
        'total_cost_of_goods', 'gross_profit', 'total_transactions',
        'grocery_sales', 'beverages_sales', 'total_cash_received',
        'total_change_given', 'posted_by', 'posted_at'
    )
    inlines = [SalesJournalLineItemInline]
    
    fieldsets = (
        ('Journal Information', {
            'fields': ('tenant', 'eod_report', 'journal_date')
        }),
        ('Financial Summary', {
            'fields': (
                'total_sales_amount', 'total_cost_of_goods', 'gross_profit',
                'total_transactions'
            )
        }),
        ('Category Breakdown', {
            'fields': ('grocery_sales', 'beverages_sales')
        }),
        ('Payment Summary', {
            'fields': ('total_cash_received', 'total_change_given')
        }),
        ('Metadata', {
            'fields': ('posted_by', 'posted_at', 'notes')
        }),
    )
    
    def has_add_permission(self, request):
        return False
    
    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(SalesJournalLineItem)
class SalesJournalLineItemAdmin(admin.ModelAdmin):
    list_display = (
        'journal', 'product', 'total_quantity_sold', 'total_sales_amount',
        'total_cost_amount', 'gross_profit'
    )
    list_filter = ('journal__journal_date', 'product__category')
    search_fields = ('product__description', 'journal__journal_date')
    readonly_fields = (
        'journal', 'product', 'total_quantity_sold', 'unit_cost',
        'unit_selling_price', 'total_sales_amount', 'total_cost_amount',
        'gross_profit', 'transaction_count'
    )
    
    def has_add_permission(self, request):
        return False
    
    def has_delete_permission(self, request, obj=None):
        return False
