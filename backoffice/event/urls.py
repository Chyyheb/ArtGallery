from django.urls import path
from . import views

app_name = "event"

urlpatterns = [
    path('', views.event_list, name='list'),
    path('create/', views.event_create, name='create'),
    path('<int:id>/', views.event_detail, name='detail'),
    path('<int:id>/edit/', views.event_edit, name='edit'),
    path('<int:id>/delete/', views.event_delete, name='delete'),
    path('<int:id>/suggest_oeuvres/', views.event_suggest_oeuvres, name='suggest_oeuvres'),
    path('<int:id>/apply_suggestions/', views.event_apply_suggestions, name='apply_suggestions'),

]
