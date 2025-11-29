from django.db import models
from django.core.validators import MinValueValidator
from decimal import Decimal
from pos.models import Tenant, User, SaleTransaction, EndOfDayReport


class SalesJournal(models.Model):
    """
    Master sales journal that consolidates accepted EOD reports.
    Each journal entry represents one day's accepted sales.
    """
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name='sales_journals')
    eod_report = models.OneToOneField(
        EndOfDayReport, 
        on_delete=models.PROTECT, 
        related_name='journal_entry'
    )
    journal_date = models.DateField(db_index=True)
    
    # Financial totals
    total_sales_amount = models.DecimalField(
        max_digits=12, 
        decimal_places=2, 
        validators=[MinValueValidator(Decimal('0'))]
    )
    total_cost_of_goods = models.DecimalField(
        max_digits=12, 
        decimal_places=2, 
        default=0,
        validators=[MinValueValidator(Decimal('0'))]
    )
    gross_profit = models.DecimalField(
        max_digits=12, 
        decimal_places=2, 
        default=0
    )
    
    # Transaction summary
    total_transactions = models.IntegerField(default=0)
    
    # Category breakdown
    grocery_sales = models.DecimalField(
        max_digits=12, 
        decimal_places=2, 
        default=0,
        validators=[MinValueValidator(Decimal('0'))]
    )
    beverages_sales = models.DecimalField(
        max_digits=12, 
        decimal_places=2, 
        default=0,
        validators=[MinValueValidator(Decimal('0'))]
    )
    
    # Payment summary
    total_cash_received = models.DecimalField(
        max_digits=12, 
        decimal_places=2, 
        default=0,
        validators=[MinValueValidator(Decimal('0'))]
    )
    total_change_given = models.DecimalField(
        max_digits=12, 
        decimal_places=2, 
        default=0,
        validators=[MinValueValidator(Decimal('0'))]
    )
    
    # Metadata
    posted_by = models.ForeignKey(
        User, 
        on_delete=models.PROTECT, 
        related_name='posted_journals'
    )
    posted_at = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True)
    
    class Meta:
        ordering = ['-journal_date']
        unique_together = ['tenant', 'journal_date']
        indexes = [
            models.Index(fields=['tenant', '-journal_date']),
            models.Index(fields=['journal_date']),
        ]
    
    def __str__(self):
        return f"Sales Journal - {self.journal_date} - ${self.total_sales_amount}"
    
    def calculate_gross_profit(self):
        """Calculate gross profit (Sales - COGS)"""
        self.gross_profit = self.total_sales_amount - self.total_cost_of_goods
        return self.gross_profit


class SalesJournalLineItem(models.Model):
    """
    Individual line items in the sales journal.
    These are aggregated from all sale transactions for the day.
    """
    journal = models.ForeignKey(
        SalesJournal, 
        on_delete=models.CASCADE, 
        related_name='line_items'
    )
    product = models.ForeignKey('pos.Product', on_delete=models.PROTECT)
    
    # Quantities
    total_quantity_sold = models.DecimalField(
        max_digits=10, 
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))]
    )
    
    # Financial details
    unit_cost = models.DecimalField(
        max_digits=10, 
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))]
    )
    unit_selling_price = models.DecimalField(
        max_digits=10, 
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))]
    )
    total_sales_amount = models.DecimalField(
        max_digits=12, 
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0'))]
    )
    total_cost_amount = models.DecimalField(
        max_digits=12, 
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0'))]
    )
    gross_profit = models.DecimalField(
        max_digits=12, 
        decimal_places=2
    )
    
    # Number of transactions this product appeared in
    transaction_count = models.IntegerField(default=1)
    
    class Meta:
        ordering = ['-total_sales_amount']
        unique_together = ['journal', 'product']
    
    def __str__(self):
        return f"{self.product.description} - {self.total_quantity_sold} units"
    
    def calculate_totals(self):
        """Calculate all financial totals"""
        self.total_sales_amount = self.total_quantity_sold * self.unit_selling_price
        self.total_cost_amount = self.total_quantity_sold * self.unit_cost
        self.gross_profit = self.total_sales_amount - self.total_cost_amount