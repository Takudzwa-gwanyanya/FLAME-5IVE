# reports/urls.py
from django.urls import path
from . import views

app_name = 'reports'

urlpatterns = [
    # Dashboard
    path('', views.sales_reports_dashboard, name='dashboard'),
    
    # Daily Sales Details
    path('daily-sales/<int:report_id>/', views.daily_sales_detail, name='daily_sales_detail'),
    path('transaction/<int:transaction_id>/', views.transaction_detail, name='transaction_detail'),
    
    # Sales Journal
    path('journal/', views.sales_journal_list, name='sales_journal_list'),
    path('journal/<int:journal_id>/', views.sales_journal_detail, name='sales_journal_detail'),
    path('journal/post/<int:report_id>/', views.post_to_journal, name='post_to_journal'),
]

