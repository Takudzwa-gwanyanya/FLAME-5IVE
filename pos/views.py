from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponse
from django.views.decorators.http import require_POST
from django.utils import timezone
from datetime import datetime, date
from decimal import Decimal
from django.db import IntegrityError, transaction
import csv
from .models import (
    Product, Supplier, InventoryItem, StockProject, StockProjectLineItem,
    SaleTransaction, SaleLineItem, EndOfDayReport, User, Tenant
)
from .forms import SupplierForm, ProductForm, StockProjectForm, StockProjectLineItemForm, ProductCSVForm

@login_required
def dashboard(request):
    """Display dashboard with key metrics"""
    tenant = request.user.tenant
    context = {
        'total_products': Product.objects.filter(tenant=tenant, is_active=True).count(),
        'low_stock_items': InventoryItem.objects.filter(
            tenant=tenant,
            quantity_on_hand__lt=10
        ).count(),
        'pending_stock_projects': StockProject.objects.filter(
            tenant=tenant,
            status='pending'
        ).count(),
    }
    return render(request, 'pos/dashboard.html', context)

@login_required
def product_list(request):
    """List all products for the tenant"""
    tenant = request.user.tenant
    products = Product.objects.filter(tenant=tenant).order_by('description')
    context = {'products': products}
    return render(request, 'pos/product_list.html', context)

@login_required
def product_create(request):
    """Create a new product"""
    tenant = request.user.tenant
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES)
        if form.is_valid():
            product = form.save(commit=False)
            product.tenant = tenant
            product.save()

            # Create corresponding inventory item
            InventoryItem.objects.create(
                tenant=tenant,
                product=product,
                quantity_on_hand=0
            )
            return redirect('product_list')
    else:
        form = ProductForm()

    context = {'form': form, 'action': 'Create'}
    return render(request, 'pos/product_form.html', context)


@login_required
def product_csv_upload(request):
    tenant = request.user.tenant
    if request.method == 'POST':
        form = ProductCSVForm(request.POST, request.FILES)
        if form.is_valid():
            csv_file = request.FILES['csv_file']
            decoded_file = csv_file.read().decode('utf-8').splitlines()
            reader = csv.DictReader(decoded_file)
            
            products_to_create = []
            inventory_items_to_create = []
            errors = []

            for i, row in enumerate(reader):
                try:
                    with transaction.atomic():
                        product = Product(
                            tenant=tenant,
                            description=row['Description'],
                            category=row['Category'],
                            unit_cost=Decimal(row['Unit Cost']),
                            selling_price=Decimal(row['Selling Price']),
                            is_active=True # Products inherit active status when importing
                        )
                        product.save()
                        
                        inventory_item = InventoryItem(
                            tenant=tenant,
                            product=product,
                            quantity_on_hand=0
                        )
                        inventory_item.save()

                except KeyError as e:
                    errors.append(f"Row {i+1}: Missing column - {e}. Required: Description, Category, Unit Cost, Selling Price.")
                except ValueError as e:
                    errors.append(f"Row {i+1}: Data conversion error - {e}. Ensure numerical fields are correct.")
                except IntegrityError as e:
                    errors.append(f"Row {i+1}: Database error - {e}. Product might already exist or other integrity issue.")
                except Exception as e:
                    errors.append(f"Row {i+1}: An unexpected error occurred - {e}.")

            if errors:
                context = {'form': form, 'errors': errors}
                return render(request, 'pos/product_import_csv.html', context)
            
            return redirect('product_list')
    else:
        form = ProductCSVForm()
    
    return render(request, 'pos/product_import_csv.html', {'form': form})

@login_required
def download_csv_template(request):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="product_template.csv"'

    writer = csv.writer(response)
    writer.writerow(['Description', 'Category', 'Unit Cost', 'Selling Price']) # Headers
    
    return response


@login_required
def product_update(request, pk):
    """Update an existing product"""
    tenant = request.user.tenant
    product = get_object_or_404(Product, pk=pk, tenant=tenant)
    
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            form.save()
            return redirect('product_list')
    else:
        form = ProductForm(instance=product)
    
    context = {
        'form': form,
        'action': 'Update',
        'is_update': True
    }
    return render(request, 'pos/product_form.html', context)

@login_required
def supplier_list(request):
    """List all suppliers for the tenant"""
    tenant = request.user.tenant
    suppliers = Supplier.objects.filter(tenant=tenant).order_by('name')
    context = {'suppliers': suppliers}
    return render(request, 'pos/supplier_list.html', context)

@login_required
def supplier_create(request):
    """Create a new supplier"""
    tenant = request.user.tenant
    if request.method == 'POST':
        form = SupplierForm(request.POST)
        if form.is_valid():
            supplier = form.save(commit=False)
            supplier.tenant = tenant
            supplier.save()
            return redirect('supplier_list')
    else:
        form = SupplierForm()
    
    context = {'form': form, 'action': 'Create'}
    return render(request, 'pos/supplier_form.html', context)

@login_required
def inventory_list(request):
    """List all inventory items for the tenant"""
    tenant = request.user.tenant
    inventory_items = InventoryItem.objects.filter(tenant=tenant).select_related('product')
    
    total_value = sum(item.total_value for item in inventory_items)
    low_stock = inventory_items.filter(quantity_on_hand__lt=10)
    
    context = {
        'inventory_items': inventory_items,
        'total_value': total_value,
        'low_stock_count': low_stock.count()
    }
    return render(request, 'pos/inventory_list.html', context)

@login_required
def stock_project_list(request):
    """List all stock projects for the tenant"""
    tenant = request.user.tenant
    stock_projects = StockProject.objects.filter(tenant=tenant).select_related('supplier', 'created_by')
    context = {'stock_projects': stock_projects}
    return render(request, 'pos/stock_project_list.html', context)

@login_required
def stock_project_create(request):
    """Create a new stock project"""
    tenant = request.user.tenant
    if request.method == 'POST':
        form = StockProjectForm(request.POST)
        if form.is_valid():
            stock_project = form.save(commit=False)
            stock_project.tenant = tenant
            stock_project.created_by = request.user
            stock_project.save()
            
            # Add line items
            product_ids = request.POST.getlist('product_ids[]')
            quantities = request.POST.getlist('quantities[]')
            
            for product_id, quantity in zip(product_ids, quantities):
                if quantity and product_id:
                    try:
                        StockProjectLineItem.objects.create(
                            stock_project=stock_project,
                            product_id=product_id,
                            quantity_received=Decimal(quantity)
                        )
                    except Exception:
                        pass
            
            return redirect('stock_project_list')
    else:
        form = StockProjectForm()
    
    suppliers = Supplier.objects.filter(tenant=tenant)
    products = Product.objects.filter(tenant=tenant, is_active=True)
    context = {
        'form': form,
        'suppliers': suppliers,
        'products': products,
        'action': 'Create'
    }
    return render(request, 'pos/stock_project_form.html', context)

@login_required
def stock_project_accept(request, pk):
    """Accept a stock project and update inventory"""
    tenant = request.user.tenant
    stock_project = get_object_or_404(StockProject, pk=pk, tenant=tenant)
    
    if request.method == 'POST':
        stock_project.status = 'accepted'
        stock_project.accepted_by = request.user
        stock_project.accepted_at = timezone.now()
        stock_project.save()
        
        # Update inventory
        for line_item in stock_project.line_items.all():
            inventory = InventoryItem.objects.get(
                tenant=tenant,
                product=line_item.product
            )
            inventory.quantity_on_hand += line_item.quantity_received
            inventory.save()
        
        return redirect('stock_project_list')
    
    context = {'stock_project': stock_project}
    return render(request, 'pos/stock_project_accept.html', context)

@login_required
def pos_interface(request):
    """POS interface for processing sales"""
    tenant = request.user.tenant
    products = Product.objects.filter(tenant=tenant, is_active=True).select_related('inventory')
    context = {'products': products}
    return render(request, 'pos/pos_interface.html', context)

@login_required
@require_POST
def process_sale(request):
    """Process a sale transaction"""
    tenant = request.user.tenant
    
    try:
        total_amount = Decimal(request.POST.get('total_amount', 0))
        cash_tendered = Decimal(request.POST.get('cash_tendered', 0))
        change_given = cash_tendered - total_amount
        
        # Check if today's EOD report is already accepted (locked)
        today = timezone.now().date()
        eod_report = EndOfDayReport.objects.filter(
            tenant=tenant,
            report_date=today,
            status='accepted'
        ).first()
        
        if eod_report:
            return JsonResponse({
                'status': 'error', 
                'message': 'Today\'s sales are locked. EOD report has been accepted.'
            }, status=403)
        
        # Create sale transaction
        sale = SaleTransaction.objects.create(
            tenant=tenant,
            cashier=request.user,
            total_amount=total_amount,
            cash_tendered=cash_tendered,
            change_given=change_given
        )
        
        # Add line items
        product_ids = request.POST.getlist('product_ids[]')
        quantities = request.POST.getlist('quantities[]')
        unit_prices = request.POST.getlist('unit_prices[]')
        line_totals = request.POST.getlist('line_totals[]')
        
        for product_id, quantity, unit_price, line_total in zip(
            product_ids, quantities, unit_prices, line_totals
        ):
            if quantity:
                SaleLineItem.objects.create(
                    sale_transaction=sale,
                    product_id=product_id,
                    quantity_sold=Decimal(quantity),
                    unit_price=Decimal(unit_price),
                    line_total=Decimal(line_total)
                )
                
                # Update inventory
                inventory = InventoryItem.objects.get(
                    tenant=tenant,
                    product_id=product_id
                )
                inventory.quantity_on_hand -= Decimal(quantity)
                inventory.save()
        
        return JsonResponse({'status': 'success', 'sale_id': sale.id})
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=400)

@login_required
def eod_list(request):
    """List end of day reports"""
    tenant = request.user.tenant
    eod_reports = EndOfDayReport.objects.filter(tenant=tenant).order_by('-report_date')
    context = {'reports': eod_reports}
    return render(request, 'pos/eod_list.html', context)

@login_required
def eod_submit(request):
    """Submit an end of day report"""
    tenant = request.user.tenant
    
    # Check if user is cashier
    if request.user.role != 'cashier':
        return redirect('eod_list')
    
    if request.method == 'POST':
        # Get today's date in the configured timezone
        today = timezone.now().date()
        
        # Calculate totals from sales for the day
        sales = SaleTransaction.objects.filter(
            tenant=tenant,
            timestamp__date=today
        )
        
        total_sales = sum(sale.total_amount for sale in sales) if sales.exists() else Decimal('0')
        total_transactions = sales.count()
        
        # Calculate by category
        grocery_sales = sum(
            line.line_total for line in SaleLineItem.objects.filter(
                sale_transaction__tenant=tenant,
                sale_transaction__timestamp__date=today,
                product__category='grocery'
            )
        ) or Decimal('0')
        
        beverages_sales = sum(
            line.line_total for line in SaleLineItem.objects.filter(
                sale_transaction__tenant=tenant,
                sale_transaction__timestamp__date=today,
                product__category='beverages'
            )
        ) or Decimal('0')
        
        eod_report, created = EndOfDayReport.objects.get_or_create(
            tenant=tenant,
            report_date=today,
            defaults={
                'total_sales_amount': total_sales,
                'total_transactions': total_transactions,
                'grocery_sales': grocery_sales,
                'beverages_sales': beverages_sales,
                'submitted_by': request.user
            }
        )
        
        if not created:
            # Update existing report
            eod_report.total_sales_amount = total_sales
            eod_report.total_transactions = total_transactions
            eod_report.grocery_sales = grocery_sales
            eod_report.beverages_sales = beverages_sales
            eod_report.submitted_by = request.user
            eod_report.submitted_at = timezone.now()
            eod_report.save()
        
        return redirect('eod_list')
    
    # GET request - show summary for submission
    today = timezone.now().date()
    
    # Get today's sales
    sales = SaleTransaction.objects.filter(
        tenant=tenant,
        timestamp__date=today
    )
    
    total_sales = sum(sale.total_amount for sale in sales) if sales.exists() else Decimal('0')
    total_transactions = sales.count()
    
    # Calculate by category
    grocery_sales = sum(
        line.line_total for line in SaleLineItem.objects.filter(
            sale_transaction__tenant=tenant,
            sale_transaction__timestamp__date=today,
            product__category='grocery'
        )
    ) or Decimal('0')
    
    beverages_sales = sum(
        line.line_total for line in SaleLineItem.objects.filter(
            sale_transaction__tenant=tenant,
            sale_transaction__timestamp__date=today,
            product__category='beverages'
        )
    ) or Decimal('0')
    
    # Check if already submitted today
    existing_report = EndOfDayReport.objects.filter(
        tenant=tenant,
        report_date=today
    ).first()
    
    context = {
        'total_sales': total_sales,
        'total_transactions': total_transactions,
        'grocery_sales': grocery_sales,
        'beverages_sales': beverages_sales,
        'existing_report': existing_report
    }
    return render(request, 'pos/eod_submit.html', context)

@login_required
def eod_accept(request, pk):
    """Accept an end of day report"""
    tenant = request.user.tenant
    report = get_object_or_404(EndOfDayReport, pk=pk, tenant=tenant)
    
    # Only owner can accept reports
    if request.user.role != 'owner':
        return redirect('eod_list')
    
    if request.method == 'POST':
        action = request.POST.get('action', 'accept')
        
        if action == 'accept':
            report.status = 'accepted'
            report.accepted_by = request.user
            report.accepted_at = timezone.now()
            report.save()
        elif action == 'unlock':
            report.status = 'submitted'
            report.accepted_by = None
            report.accepted_at = None
            report.save()
        
        return redirect('eod_list')
    
    context = {'report': report}
    return render(request, 'pos/eod_accept.html', context)
