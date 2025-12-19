from django.shortcuts import render, get_object_or_404, redirect
from core.models import Oeuvre
from django.core.paginator import Paginator
from django.contrib import messages
from django.shortcuts import render,redirect
from core.models import User
from django.contrib import messages
from backoffice.forms import ProfileUpdateForm, PasswordChangeForm
from django.contrib.auth.hashers import make_password


# Create your views here.
from django.shortcuts import render

from core.models import Commande
def dashboard(request):
    return render(request, 'index.html')

def oeuvre_detail_backoffice(request, id):
    """Voir les détails d'une œuvre dans le backoffice"""
    oeuvre = get_object_or_404(Oeuvre, idOeuvres=id)
    
    # Gestion sécurisée des URLs de fichiers
    media_url = None
    pdf_url = None
    
    try:
        if oeuvre.media_file and oeuvre.media_file.name:
            media_url = oeuvre.media_file.url
    except ValueError:
        media_url = None
    
    try:
        if oeuvre.pdf_file and oeuvre.pdf_file.name:
            pdf_url = oeuvre.pdf_file.url
    except ValueError:
        pdf_url = None
    
    # AJOUT: Debug pour vérifier l'accès aux fichiers
    print(f"Détail œuvre: {oeuvre.nom}")
    if oeuvre.media_file:
        print(f"  - Fichier média: {media_url}")
    if oeuvre.pdf_file:
        print(f"  - Fichier PDF: {pdf_url}")
    
    context = {
        'oeuvre': oeuvre,
        'media_url': media_url,
        'pdf_url': pdf_url,
    }
    
    return render(request, 'oeuvre_detail.html', context)

def oeuvres(request):
    # Récupérer tous les œuvres avec pagination
    oeuvres_list = Oeuvre.objects.all().order_by('-date_creation')
    
    # Compter par catégorie
    total_artworks = oeuvres_list.count()
    images_count = oeuvres_list.filter(categorie='image').count()
    videos_count = oeuvres_list.filter(categorie='video').count()
    music_count = oeuvres_list.filter(categorie='musique').count()
    
    # Pagination
    paginator = Paginator(oeuvres_list, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'oeuvres': page_obj,
        'total_artworks': total_artworks,
        'images_count': images_count,
        'videos_count': videos_count,
        'music_count': music_count,
    }
    return render(request, 'oeuvres.html', context)

def oeuvre_delete_backoffice(request, id):
    """Supprimer une œuvre depuis le backoffice"""
    oeuvre = get_object_or_404(Oeuvre, idOeuvres=id)
    
    if request.method == 'POST':
        try:
            oeuvre_nom = oeuvre.nom
            oeuvre.delete()
            messages.success(request, f'Artwork "{oeuvre_nom}" deleted successfully!')
        except Exception as e:
            messages.error(request, f'Error deleting artwork: {str(e)}')
    
    return redirect('backoffice_oeuvres')



def users(request):
    return render(request, 'users.html')

def feedback(request):
    return render(request, 'feedback.html')


def logout_view(request):
    if request.method == 'POST':
        # Clear all session data
        request.session.flush()
        messages.success(request, "You have been successfully logged out.")
        return redirect('login')
    else:
        # If someone tries to GET the logout page, redirect to home
        return redirect('login')

def commandes_list(request):
    oeuvres = Oeuvre.objects.prefetch_related('commandes').all()
    return render(request, 'commandes_list.html', {'oeuvres': oeuvres})    


def supprimer_commande(request, id_commande):
    commande = get_object_or_404(Commande, idCommande=id_commande)
    commande.delete()
    messages.success(request, "La commande a été supprimée avec succès.")
    return redirect('commandes_list')  # ✅ correspond à ton nom de route

def commande_detail(request, id_commande):
    commande = get_object_or_404(Commande, idCommande=id_commande)
    oeuvres = commande.oeuvres.all()  # œuvres liées à cette commande
    
    context = {
        'commande': commande,
        'oeuvres': oeuvres,
    }
    return render(request, 'commande_detail.html', context)

def admin_user_list_view(request):
    # Vérifier que l'utilisateur connecté est admin
    user_id = request.session.get('user_id')
    if not user_id:
        messages.error(request, "Veuillez vous connecter.")
        return redirect('login')

    current_user = User.objects.get(pk=user_id)
    if current_user.role != 'admin':
        messages.error(request, "Vous n'avez pas la permission d'accéder à cette page.")
        return redirect('index')

    # Supprimer un utilisateur si on reçoit une requête POST
    if request.method == 'POST':
        user_to_delete_id = request.POST.get('delete_user_id')
        if user_to_delete_id:
            if int(user_to_delete_id) == current_user.idUser:
                messages.error(request, "Vous ne pouvez pas supprimer votre propre compte.")
            else:
                user_to_delete = get_object_or_404(User, pk=user_to_delete_id)
                user_to_delete.delete()
                messages.success(request, f"L'utilisateur {user_to_delete.nom} {user_to_delete.prenom} a été supprimé.")

    users = User.objects.all()
    return render(request, 'list_users.html', {'users': users})




def profile_view(request):
    # 🧑‍💻 Suppose que l'utilisateur est connecté et accessible via la session
    user_id = request.session.get('user_id')
    user = User.objects.get(pk=user_id)

    if request.method == 'POST':
        if 'update_profile' in request.POST:
            profile_form = ProfileUpdateForm(request.POST, instance=user, user=user)
            password_form = PasswordChangeForm(user=user)
            if profile_form.is_valid():
                profile_form.save()
                messages.success(request, "Profil mis à jour avec succès.")
                return redirect('admin_profile')
        elif 'change_password' in request.POST:
            profile_form = ProfileUpdateForm(instance=user, user=user)
            password_form = PasswordChangeForm(request.POST, user=user)
            if password_form.is_valid():
                user.motDePasse = make_password(password_form.cleaned_data['nouveau_mot_de_passe'])
                user.save()
                messages.success(request, "Mot de passe modifié avec succès.")
                return redirect('admin_profile')
    else:
        profile_form = ProfileUpdateForm(instance=user, user=user)
        password_form = PasswordChangeForm(user=user)

    return render(request, 'profile.html', {
        'profile_form': profile_form,
        'password_form': password_form,
        'user': user
    })



from django.shortcuts import render
from django.http import JsonResponse
from .analytics import (
    predict_sales,
    load_or_train_sales_model,
    
)






from datetime import datetime, timedelta
from django.shortcuts import render
from .analytics import predict_sales, load_or_train_sales_model

def ventes_prediction(request):
    """
    Génère des prévisions de ventes pour les prochains jours.
    """
    model = load_or_train_sales_model()
    if model is None:
        return render(request, 'recommandations.html', {'predictions': []})

    # ✅ Générer les dates des 7 prochains jours
    today = datetime.today()
    future_dates = [today + timedelta(days=i) for i in range(1, 8)]

    # ✅ Prédire pour chaque jour
    predictions = []
    for d in future_dates:
        pred = predict_sales(d)
        predictions.append({
            'date': d.strftime("%Y-%m-%d"),
            'prediction': pred
        })

   

    return render(request, 'recommandations.html', {
        'predictions': predictions
        
    })




