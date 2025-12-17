from django.contrib import admin
from .models import Product


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['name', 'sku', 'price', 'total_stock', 'available_stock', 'reserved_stock']
    search_fields = ['name', 'sku']
    readonly_fields = ['available_stock', 'reserved_stock']
