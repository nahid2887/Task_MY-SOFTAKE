from django.contrib import admin
from .models import Reservation


@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    list_display = ['id', 'product', 'quantity', 'status', 'created_at', 'expires_at']
    list_filter = ['status']
    search_fields = ['product__name', 'user_identifier']
