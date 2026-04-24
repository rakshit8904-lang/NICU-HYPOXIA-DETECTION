from django.contrib import admin
from .models import Baby, VitalSign, AlertStack


@admin.register(Baby)
class BabyAdmin(admin.ModelAdmin):
    list_display = ['name', 'patient_id', 'ward', 'birth_date', 'gestational_age', 'is_active', 'created_at']
    list_filter = ['ward', 'is_active']
    search_fields = ['name', 'patient_id']


@admin.register(VitalSign)
class VitalSignAdmin(admin.ModelAdmin):
    list_display = ['baby', 'timestamp', 'spo2', 'heart_rate', 'temperature', 'pf_index', 'prediction_level']
    list_filter = ['prediction_level', 'baby']
    ordering = ['-timestamp']


@admin.register(AlertStack)
class AlertStackAdmin(admin.ModelAdmin):
    list_display = ['baby', 'level', 'message', 'timestamp', 'acknowledged']
    list_filter = ['level', 'acknowledged']
    ordering = ['-timestamp']
