from django import forms
import csv
from django.core.exceptions import ValidationError
from .models import Product, Supplier, StockProject, StockProjectLineItem

class SupplierForm(forms.ModelForm):
    class Meta:
        model = Supplier
        fields = ['name', 'contact_person', 'phone', 'email', 'address']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter supplier name',
                'required': True
            }),
            'contact_person': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter contact person name'
            }),
            'phone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter phone number',
                'type': 'tel'
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter email address',
                'type': 'email'
            }),
            'address': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Enter supplier address',
                'rows': 3
            }),
        }

class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ['description', 'category', 'unit_cost', 'selling_price', 'image', 'is_active']
        widgets = {
            'description': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter product name/description',
                'required': True
            }),
            'category': forms.Select(attrs={
                'class': 'form-control',
                'required': True
            }),
            'unit_cost': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter cost price',
                'step': '0.01',
                'min': '0.01',
                'required': True
            }),
            'selling_price': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter selling price',
                'step': '0.01',
                'min': '0.01',
                'required': True
            }),
            'image': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*'
            }),
            'is_active': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
        }

class ProductCSVForm(forms.Form):
    csv_file = forms.FileField()

    def clean_csv_file(self):
        csv_file = self.cleaned_data['csv_file']
        if not csv_file.name.endswith('.csv'):
            raise ValidationError("File must be a CSV.")
        return csv_file

class StockProjectForm(forms.ModelForm):
    class Meta:
        model = StockProject
        fields = ['supplier', 'notes']
        widgets = {
            'supplier': forms.Select(attrs={
                'class': 'form-control',
                'required': True
            }),
            'notes': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Enter any notes (optional)',
                'rows': 3
            }),
        }

class StockProjectLineItemForm(forms.ModelForm):
    class Meta:
        model = StockProjectLineItem
        fields = ['product', 'quantity_received']
        widgets = {
            'product': forms.Select(attrs={
                'class': 'form-control',
                'required': True
            }),
            'quantity_received': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter quantity',
                'step': '0.01',
                'min': '0.01',
                'required': True
            }),
        }
