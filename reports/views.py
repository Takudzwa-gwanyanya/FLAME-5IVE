from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.db.models import Sum, Count, Q
from django.utils import timezone
from django.contrib import messages
from decimal import Decimal
from datetime import datetime, timedelta

from pos.models import (
    SaleTransaction, SaleLineItem, EndOfDayReport, Product
)
from .models import SalesJournal, SalesJournalLineItem


@login_required
def daily_sales_detail(request, report_id):
    """
    View detailed sales transactions for a specific EOD report.
    Shows all individual transactions that make up the daily report.
    """
    tenant = request.user.tenant
    eod_report = get_object_or_404(
        EndOfDayReport, 
        pk=report_id, 
        tenant=tenant
    )
    
    # Get all transactions for this report date
    transactions = SaleTransaction.objects.filter(
        tenant=tenant,
        timestamp__date=eod_report.report_date
    ).select_related('cashier').prefetch_related('line_items__product').order_by('-timestamp')
    
    # Calculate summary statistics
    transaction_summary = {
        'total_transactions': transactions.count(),
        'total_sales': sum(t.total_amount for t in transactions),
        'total_cash_received': sum(t.cash_tendered for t in transactions),
        'total_change_given': sum(t.change_given for t in transactions),
    }
    
    # Product sales breakdown
    product_sales = SaleLineItem.objects.filter(
        sale_transaction__tenant=tenant,
        sale_transaction__timestamp__date=eod_report.report_date
    ).values(
        'product__description',
        'product__category'
    ).annotate(
        total_quantity=Sum('quantity_sold'),
        total_amount=Sum('line_total'),
        transaction_count=Count('sale_transaction', distinct=True)
    ).order_by('-total_amount')
    
    # Check if this report has been posted to journal
    journal_entry = None
    try:
        journal_entry = SalesJournal.objects.get(eod_report=eod_report)
    except SalesJournal.DoesNotExist:
        pass
    
    context = {
        'eod_report': eod_report,
        'transactions': transactions,
        'transaction_summary': transaction_summary,
        'product_sales': product_sales,
        'journal_entry': journal_entry,
    }
    return render(request, 'reports/daily_sales_detail.html', context)


@login_required
def transaction_detail(request, transaction_id):
    """
    View details of a single sale transaction.
    """
    tenant = request.user.tenant
    transaction = get_object_or_404(
        SaleTransaction, 
        pk=transaction_id, 
        tenant=tenant
    )
    
    line_items = transaction.line_items.select_related('product')
    
    # Calculate profit for this transaction
    total_cost = sum(
        item.quantity_sold * item.product.unit_cost 
        for item in line_items
    )
    gross_profit = transaction.total_amount - total_cost
    
    context = {
        'transaction': transaction,
        'line_items': line_items,
        'total_cost': total_cost,
        'gross_profit': gross_profit,
    }
    return render(request, 'reports/transaction_detail.html', context)


@login_required
def sales_journal_list(request):
    """
    Display the master sales journal with all posted daily entries.
    """
    tenant = request.user.tenant
    
    # Get date range filters
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    
    journals = SalesJournal.objects.filter(tenant=tenant).select_related(
        'eod_report', 'posted_by'
    )
    
    # Apply date filters if provided
    if start_date:
        journals = journals.filter(journal_date__gte=start_date)
    if end_date:
        journals = journals.filter(journal_date__lte=end_date)
    
    # Calculate summary totals
    summary = journals.aggregate(
        total_sales=Sum('total_sales_amount'),
        total_cogs=Sum('total_cost_of_goods'),
        total_profit=Sum('gross_profit'),
        total_transactions=Sum('total_transactions'),
        entry_count=Count('id')
    )
    
    context = {
        'journals': journals,
        'summary': summary,
        'start_date': start_date,
        'end_date': end_date,
    }
    return render(request, 'reports/sales_journal_list.html', context)


@login_required
def sales_journal_detail(request, journal_id):
    """
    View detailed breakdown of a sales journal entry.
    Shows product-level aggregation for the day.
    """
    tenant = request.user.tenant
    journal = get_object_or_404(
        SalesJournal, 
        pk=journal_id, 
        tenant=tenant
    )
    
    line_items = journal.line_items.select_related('product').order_by('-total_sales_amount')
    
    # Get the original transactions for this day
    transactions = SaleTransaction.objects.filter(
        tenant=tenant,
        timestamp__date=journal.journal_date
    ).count()
    
    context = {
        'journal': journal,
        'line_items': line_items,
        'transactions_count': transactions,
    }
    return render(request, 'reports/sales_journal_detail.html', context)


@login_required
def post_to_journal(request, report_id):
    """
    Post an accepted EOD report to the sales journal.
    Only owners can do this, and only for accepted reports.
    """
    tenant = request.user.tenant
    
    # Check user role
    if request.user.role != 'owner':
        messages.error(request, 'Only owners can post to the sales journal.')
        return redirect('reports:daily_sales_detail', report_id=report_id)
    
    eod_report = get_object_or_404(
        EndOfDayReport, 
        pk=report_id, 
        tenant=tenant
    )
    
    # Verify report is accepted
    if eod_report.status != 'accepted':
        messages.error(request, 'Only accepted EOD reports can be posted to the journal.')
        return redirect('reports:daily_sales_detail', report_id=report_id)
    
    # Check if already posted
    if hasattr(eod_report, 'journal_entry'):
        messages.warning(request, 'This report has already been posted to the journal.')
        return redirect('reports:sales_journal_detail', journal_id=eod_report.journal_entry.id)
    
    if request.method == 'POST':
        try:
            # Get all transactions for this date
            transactions = SaleTransaction.objects.filter(
                tenant=tenant,
                timestamp__date=eod_report.report_date
            )
            
            # Calculate totals
            total_cash_received = sum(t.cash_tendered for t in transactions)
            total_change_given = sum(t.change_given for t in transactions)
            
            # Aggregate product sales for the day
            product_aggregates = {}
            for transaction in transactions:
                for line_item in transaction.line_items.all():
                    product_id = line_item.product.id
                    
                    if product_id not in product_aggregates:
                        product_aggregates[product_id] = {
                            'product': line_item.product,
                            'quantity': Decimal('0'),
                            'sales_amount': Decimal('0'),
                            'cost_amount': Decimal('0'),
                            'transaction_count': 0,
                            'transactions': set()
                        }
                    
                    agg = product_aggregates[product_id]
                    agg['quantity'] += line_item.quantity_sold
                    agg['sales_amount'] += line_item.line_total
                    agg['cost_amount'] += (line_item.quantity_sold * line_item.product.unit_cost)
                    
                    if transaction.id not in agg['transactions']:
                        agg['transactions'].add(transaction.id)
                        agg['transaction_count'] += 1
            
            # Calculate total COGS
            total_cogs = sum(agg['cost_amount'] for agg in product_aggregates.values())
            
            # Create journal entry
            journal = SalesJournal.objects.create(
                tenant=tenant,
                eod_report=eod_report,
                journal_date=eod_report.report_date,
                total_sales_amount=eod_report.total_sales_amount,
                total_cost_of_goods=total_cogs,
                total_transactions=eod_report.total_transactions,
                grocery_sales=eod_report.grocery_sales,
                beverages_sales=eod_report.beverages_sales,
                total_cash_received=total_cash_received,
                total_change_given=total_change_given,
                posted_by=request.user,
                notes=request.POST.get('notes', '')
            )
            
            # Calculate and save gross profit
            journal.calculate_gross_profit()
            journal.save()
            
            # Create line items
            for product_id, agg in product_aggregates.items():
                product = agg['product']
                line_item = SalesJournalLineItem(
                    journal=journal,
                    product=product,
                    total_quantity_sold=agg['quantity'],
                    unit_cost=product.unit_cost,
                    unit_selling_price=product.selling_price,
                    transaction_count=agg['transaction_count']
                )
                line_item.calculate_totals()
                line_item.save()
            
            messages.success(request, f'Successfully posted to sales journal for {eod_report.report_date}')
            return redirect('reports:sales_journal_detail', journal_id=journal.id)
            
        except Exception as e:
            messages.error(request, f'Error posting to journal: {str(e)}')
            return redirect('reports:daily_sales_detail', report_id=report_id)
    
    # GET request - show confirmation page
    # Preview what will be posted
    transactions = SaleTransaction.objects.filter(
        tenant=tenant,
        timestamp__date=eod_report.report_date
    )
    
    # Calculate preview totals
    total_cogs = Decimal('0')
    for transaction in transactions:
        for line_item in transaction.line_items.all():
            total_cogs += (line_item.quantity_sold * line_item.product.unit_cost)
    
    gross_profit = eod_report.total_sales_amount - total_cogs
    
    context = {
        'eod_report': eod_report,
        'total_cogs': total_cogs,
        'gross_profit': gross_profit,
        'transaction_count': transactions.count(),
    }
    return render(request, 'reports/post_to_journal.html', context)


@login_required
def sales_reports_dashboard(request):
    """
    Main dashboard for sales reports showing key metrics and summaries.
    """
    tenant = request.user.tenant
    
    # Get date range (default to last 30 days)
    end_date = timezone.now().date()
    start_date = end_date - timedelta(days=30)
    
    # EOD Reports summary
    eod_pending = EndOfDayReport.objects.filter(
        tenant=tenant,
        status='submitted'
    ).count()
    
    eod_accepted = EndOfDayReport.objects.filter(
        tenant=tenant,
        status='accepted'
    ).count()
    
    # Journal entries summary (last 30 days)
    recent_journals = SalesJournal.objects.filter(
        tenant=tenant,
        journal_date__gte=start_date
    ).aggregate(
        total_sales=Sum('total_sales_amount'),
        total_profit=Sum('gross_profit'),
        entry_count=Count('id')
    )
    
    # Recent unposted accepted reports
    unposted_reports = EndOfDayReport.objects.filter(
        tenant=tenant,
        status='accepted'
    ).exclude(
        id__in=SalesJournal.objects.filter(tenant=tenant).values_list('eod_report_id', flat=True)
    ).order_by('-report_date')[:5]
    
    # Recent journal entries
    recent_journal_entries = SalesJournal.objects.filter(
        tenant=tenant
    ).select_related('eod_report', 'posted_by').order_by('-journal_date')[:10]
    
    context = {
        'eod_pending': eod_pending,
        'eod_accepted': eod_accepted,
        'recent_journals': recent_journals,
        'unposted_reports': unposted_reports,
        'recent_journal_entries': recent_journal_entries,
    }
    return render(request, 'reports/dashboard.html', context)