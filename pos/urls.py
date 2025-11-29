from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    # Authentication
    path('login/', auth_views.LoginView.as_view(template_name='pos/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    
    # Dashboard
    path('', views.dashboard, name='dashboard'),
    
    # Product Management
    path('products/', views.product_list, name='product_list'),
    path('products/create/', views.product_create, name='product_create'),
    path('products/import-csv/', views.product_csv_upload, name='product_csv_upload'),
    path('products/download-template/', views.download_csv_template, name='download_csv_template'),
    path('products/<int:pk>/update/', views.product_update, name='product_update'),
    
    # Supplier Management
    path('suppliers/', views.supplier_list, name='supplier_list'),
    path('suppliers/create/', views.supplier_create, name='supplier_create'),
    
    # Inventory
    path('inventory/', views.inventory_list, name='inventory_list'),
    
    # Stock Projects
    path('stock-projects/', views.stock_project_list, name='stock_project_list'),
    path('stock-projects/create/', views.stock_project_create, name='stock_project_create'),
    path('stock-projects/<int:pk>/accept/', views.stock_project_accept, name='stock_project_accept'),
    
    # POS
    path('pos/', views.pos_interface, name='pos_interface'),
    path('pos/process-sale/', views.process_sale, name='process_sale'),
    
    # End of Day Reports
    path('eod/', views.eod_list, name='eod_list'),
    path('eod/submit/', views.eod_submit, name='eod_submit'),
    path('eod/<int:pk>/accept/', views.eod_accept, name='eod_accept'),
]
