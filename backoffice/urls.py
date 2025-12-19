from django.urls import path, include
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
   
    path('oeuvres/', views.oeuvres, name='backoffice_oeuvres'),
     path('oeuvres/<int:id>/', views.oeuvre_detail_backoffice, name='backoffice_oeuvre_detail'),
     path('oeuvres/<int:id>/delete/', views.oeuvre_delete_backoffice, name='backoffice_oeuvre_delete'),
    
    path('commandes/', views.commandes_list, name='commandes_list'),
    path('users/', views.users, name='users'),
    path('feedback/', views.feedback, name='feedback'),
    path('profile/',views.profile_view,name='admin_profile'),
    path('logout/', views.logout_view, name='logout'),
    path('list_users/', views.admin_user_list_view, name='admin_user_list'),

    path('commandes/supprimer/<int:id_commande>/', views.supprimer_commande, name='supprimer_commande'),
    path('commandes/<int:id_commande>/', views.commande_detail, name='commande_detail'),

    path('events/', include('backoffice.event.urls')),
    path('ventes/prediction/', views.ventes_prediction, name='ventes_prediction'),

]
