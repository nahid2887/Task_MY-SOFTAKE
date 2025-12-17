from django.contrib import admin
from .models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ['timestamp', 'action', 'object_type', 'object_id', 'actor']
    list_filter = ['action', 'object_type']
    search_fields = ['actor', 'object_id']
    readonly_fields = ['timestamp', 'action', 'object_type', 'object_id', 'actor', 'old_value', 'new_value', 'metadata']
