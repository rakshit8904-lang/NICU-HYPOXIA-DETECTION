from django.contrib import admin
from django.urls import path
from neonatal_app import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.dashboard, name='dashboard'),
    path('baby/<int:baby_id>/', views.baby_detail, name='baby_detail'),

    # API
    path('api/vitals/submit/', views.api_submit_vitals, name='api_submit_vitals'),
    path('api/vitals/<int:baby_id>/history/', views.api_vitals_history, name='api_vitals_history'),
    path('api/babies/status/', views.api_babies_status, name='api_babies_status'),
    path('api/babies/add/', views.api_add_baby, name='api_add_baby'),
    path('api/alerts/<int:baby_id>/stack/', views.api_alert_stack, name='api_alert_stack'),
    path('api/alerts/<int:baby_id>/acknowledge/', views.api_acknowledge_alert, name='api_acknowledge_alert'),
]
