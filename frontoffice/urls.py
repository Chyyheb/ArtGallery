from django.urls import include, path
from . import views


urlpatterns = [
    path('', views.indexHome, name='index'),
     # URLs pour les œuvres
    path('oeuvres/', views.oeuvres, name='oeuvres'),
    path('oeuvres/create/', views.oeuvre_create, name='oeuvre_create'),
    path('oeuvres/<int:id>/', views.oeuvre_detail, name='oeuvre_detail'),
    path('oeuvres/<int:id>/edit/', views.oeuvre_edit, name='oeuvre_edit'),
    path('oeuvres/<int:id>/delete/', views.oeuvre_delete, name='oeuvre_delete'),
    path('oeuvre/<int:oeuvre_id>/feedback/add/', views.feedback_add, name='feedback_add'),
    path('feedback/delete/<int:feedback_id>/', views.feedback_delete, name='feedback_delete'),
    path('feedback/edit/<int:feedback_id>/', views.feedback_edit, name='feedback_edit'),
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
  
    path('add-to-cart/<int:id_oeuvre>/', views.add_to_cart, name='add_to_cart'),
    path('panier/', views.panier, name='panier'),
    path('valider-commande/', views.valider_commande, name='valider_commande'),
    path('commandes/', views.commandelist, name='commandelist'), 
    path('remove-from-cart/<int:id_oeuvre>/', views.remove_from_cart, name='remove_from_cart'),


    path('evenements/', views.event_list, name='event_list'),
    path('evenements/<int:id>/', views.event_detail, name='event_detail'),
    path('evenements/<int:id>/participer/', views.participer_event, name='participer_event'),
    path('evenements/<int:id>/rate/', views.rate_event_ai, name='rate_event_ai'),
    path('evenements/<int:id>/get-rating/', views.get_event_rating, name='get_event_rating'),
    path('profile/',views.profile_view,name='user_profile'),
    path('forgot-password/', views.forgot_password_view, name='forgot_password'),
    path('reset-password/<str:token>/', views.reset_password_view, name='reset_password'),
    path('commandes_artiste/', views.commandes_artiste, name='commandes_artiste'),
    path("chat-trends/", views.chat_trends, name="chat_trends"),

]
