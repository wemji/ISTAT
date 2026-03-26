from django.contrib import admin
from .models import Incident, Comment, IncidentHistory


@admin.register(Incident)
class IncidentAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'priority', 'status', 'reported_by', 'assigned_to', 'created_at', 'days_open')
    list_filter = ('priority', 'status', 'category', 'created_at')
    search_fields = ('title', 'description', 'category')
    readonly_fields = ('created_at', 'updated_at', 'resolved_at')
    
    fieldsets = (
        ('Incident Details', {
            'fields': ('title', 'description', 'category', 'priority', 'status')
        }),
        ('Assignment', {
            'fields': ('reported_by', 'assigned_to')
        }),
        ('Resolution', {
            'fields': ('resolution_notes', 'resolved_at')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def days_open(self, obj):
        return obj.get_days_open()
    days_open.short_description = 'Days Open'


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ('id', 'incident', 'author', 'created_at')
    list_filter = ('created_at', 'author')
    search_fields = ('incident__title', 'text', 'author__username')
    readonly_fields = ('created_at', 'updated_at')
    
    fieldsets = (
        ('Comment Details', {
            'fields': ('incident', 'author', 'text')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(IncidentHistory)
class IncidentHistoryAdmin(admin.ModelAdmin):
    list_display = ('id', 'incident', 'action', 'changed_by', 'created_at')
    list_filter = ('action', 'created_at', 'changed_by')
    search_fields = ('incident__title', 'description')
    readonly_fields = ('incident', 'action', 'changed_by', 'description', 'old_value', 'new_value', 'created_at')
    
    def has_add_permission(self, request):
        # Prevent manual addition of history records
        return False
    
    def has_delete_permission(self, request, obj=None):
        # Prevent deletion of history records
        return False
