from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from core.models import Oeuvre
from core.models import Event
from django.contrib import messages
from .forms import OeuvreForm, FeedbackForm
from django.db.models import Count, Avg
from collections import Counter
import json
import re
import google.generativeai as genai
from collections import Counter
# Create your views here.
from django.shortcuts import render
from django.shortcuts import render,redirect
from django.contrib import messages
from django.contrib.auth.hashers import make_password, check_password
from core.models import User, PasswordResetToken
from core.models import Feedback
from frontoffice.user.forms import RegisterForm
from .forms import OeuvreForm
from .models import EventRating  # ← AJOUTEZ CET IMPORT
from django.utils import timezone  # ← AJOUTEZ CET IMPORT

from .services.gemini_service import EventAnalysisService

import json

import os
from django.shortcuts import render, get_object_or_404, redirect
from core.models import Oeuvre, Commande
from .forms import CommandeForm
from django.shortcuts import render

from django.core.mail import send_mail
from django.conf import settings

# your_django_app/views.py
from django.shortcuts import render
from django.http import HttpResponse, JsonResponse
# your_django_app/services/stability_service.py
import io
import stability_sdk.interfaces.gooseai.generation.generation_pb2 as generation
from stability_sdk import client
from PIL import Image
from django.conf import settings
from frontoffice.user.forms import RegisterForm ,ProfileUpdateForm, PasswordChangeForm
from django.core.mail import send_mail
from django.utils.crypto import get_random_string
from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.contrib.auth.hashers import check_password
from django.contrib.auth.decorators import login_required
from django.urls import reverse

import os
def indexHome(request):
    try:
        # ⚙️ Charger toutes les œuvres sans trier au niveau SQL
        oeuvres = list(Oeuvre.objects.all())

        # ⚙️ Tri côté Python pour éviter l'erreur Djongo
        oeuvres_trending = sorted(
            oeuvres,
            key=lambda o: getattr(o, "date_creation", None) or 0,
            reverse=True
        )
    except Exception as e:
        print(f"Erreur dans indexHome : {e}")
        oeuvres_trending = []

    context = {
        'oeuvres_trending': oeuvres_trending,
    }
    return render(request, 'home.html', context)



def index(request):
    try:
        user_id = request.session.get('user_id')
        context = {}
        
        print(f"DEBUG: Session user_id = {user_id}")  # Debug
        
        if user_id:
            try:
                user = User.objects.get(idUser=user_id)
                context['user'] = user
                print(f"DEBUG: User found: {user.prenom}")  # Debug
            except User.DoesNotExist:
                print("DEBUG: User not found in database")  # Debug
                # Clear invalid session
                request.session.flush()
        else:
            print("DEBUG: No user_id in session")  # Debug
            context['user'] = None
        
        return render(request, 'home.html', context)
        
    except Exception as e:
        print(f"DEBUG: Error in home_page: {str(e)}")  # Debug
        return render(request, 'home.html', {'user': None})
        
    except Exception as e:
        print(f"DEBUG: Error in home_page: {str(e)}")  # Debug
        # Return empty context on error
        return render(request, 'home.html', {})



def register_view(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.motDePasse = make_password(form.cleaned_data['motDePasse'])
            user.save()
            messages.success(request, "Registration successful! You can now log in.")
            return redirect('login')
        else:
            # Pass back the form so we can use its errors like in feedback_form
            return render(request, 'register.html', {'form': form})
    else:
        form = RegisterForm()
    return render(request, 'register.html', {'form': form})


def login_view(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        motDePasse = request.POST.get('motDePasse')

        try:
            user = User.objects.get(email=email)
            if check_password(motDePasse, user.motDePasse):
                request.session['user_id'] = user.idUser
                request.session['user_role'] = user.role
                messages.success(request, f"Welcome, {user.nom}!")
                
                # Redirect based on user role
                if user.role == 'admin':
                    return redirect('dashboard')  # Redirect to admin dashboard
                else:
                    return redirect('index')  # Redirect to home page for clients/artists
                    
            else:
                messages.error(request, "Invalid password.")
        except User.DoesNotExist:
            messages.error(request, "User not found.")

    return render(request, 'login.html')

def oeuvres(request):
    """Liste toutes les œuvres"""
    oeuvres_list = Oeuvre.objects.all().order_by('-date_creation')
    
    # Filtres
    categorie = request.GET.get('categorie')
    if categorie:
        oeuvres_list = oeuvres_list.filter(categorie=categorie)
    
    methode = request.GET.get('methode')
    if methode:
        oeuvres_list = oeuvres_list.filter(methode_creation=methode)
    
    # AJOUT: Debug pour vérifier les PDF
    for oeuvre in oeuvres_list:
        if oeuvre.categorie == 'musique' and oeuvre.pdf_file:
            print(f"Œuvre musicale avec PDF: {oeuvre.nom} - {oeuvre.pdf_file.url}")
    
    context = {
        'oeuvres': oeuvres_list,
        'categories': Oeuvre.CATEGORIE_CHOICES,
        'methodes': Oeuvre.METHODE_CREATION_CHOICES,
    }
    return render(request, 'oeuvres/list.html', context)
from django.shortcuts import redirect
from django.contrib import messages

def oeuvre_create(request):
    """Créer une nouvelle œuvre avec formulaire Django"""
    user_id = request.session.get('user_id')
    if not user_id:
        messages.error(request, "Vous devez être connecté pour créer une œuvre.")
        return redirect('login')

    try:
        user = User.objects.get(idUser=user_id)
    except User.DoesNotExist:
        messages.error(request, "Utilisateur introuvable.")
        return redirect('login')

    if user.role != 'artiste':
        messages.error(request, "Seuls les artistes peuvent créer des œuvres.")
        return redirect('index')  # Ou une autre page autorisée

    if request.method == 'POST':
        form = OeuvreForm(request.POST, request.FILES)
        if form.is_valid():
            try:
                oeuvre = form.save(commit=False)
                oeuvre.auteur = user  # Lier l'œuvre à l'artiste connecté
                oeuvre.save()
                
                success_message = 'Œuvre créée avec succès!'
                if oeuvre.categorie == 'musique' and oeuvre.pdf_file:
                    success_message += ' Document PDF ajouté.'
                
                messages.success(request, success_message)
                return redirect('oeuvres')
            except Exception as e:
                messages.error(request, f'Erreur lors de la création: {str(e)}')
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    if field == 'pdf_file':
                        messages.error(request, f"📄 Document PDF: {error}")
                    else:
                        messages.error(request, f"{form.fields[field].label}: {error}")
    else:
        form = OeuvreForm()

    context = {
        'form': form,
        'categories': Oeuvre.CATEGORIE_CHOICES,
        'methodes': Oeuvre.METHODE_CREATION_CHOICES,
    }
    return render(request, 'oeuvres/create.html', context)

def oeuvre_edit(request, id):
    """Modifier une œuvre existante"""
    oeuvre = get_object_or_404(Oeuvre, idOeuvres=id)
    
    if request.method == 'POST':
        form = OeuvreForm(request.POST, request.FILES, instance=oeuvre)
        if form.is_valid():
            try:
                form.save()
                
                # AJOUT: Message de succès avec info PDF
                success_message = 'Œuvre modifiée avec succès!'
                if oeuvre.categorie == 'musique' and oeuvre.pdf_file:
                    success_message += ' Document PDF mis à jour.'
                
                messages.success(request, success_message)
                return redirect('oeuvres')
            except Exception as e:
                messages.error(request, f'Erreur lors de la modification: {str(e)}')
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    # AJOUT: Gestion spécifique pour les erreurs PDF
                    if field == 'pdf_file':
                        messages.error(request, f"📄 Document PDF: {error}")
                    else:
                        messages.error(request, f"{form.fields[field].label}: {error}")
    else:
        form = OeuvreForm(instance=oeuvre)
    
    context = {
        'form': form,
        'oeuvre': oeuvre,
    }
    return render(request, 'oeuvres/edit.html', context)

def oeuvre_delete(request, id):
    """Supprimer une œuvre"""
    oeuvre = get_object_or_404(Oeuvre, idOeuvres=id)
    
    if request.method == 'POST':
        try:
            # AJOUT: Récupérer le nom avant suppression pour le message
            oeuvre_nom = oeuvre.nom
            oeuvre.delete()
            messages.success(request, f'Œuvre "{oeuvre_nom}" supprimée avec succès!')
        except Exception as e:
            messages.error(request, f'Erreur lors de la suppression: {str(e)}')
    
    return redirect('oeuvres')

def oeuvre_detail(request, id):
    """Voir les détails d'une œuvre"""
    oeuvre = get_object_or_404(Oeuvre, idOeuvres=id)
    
    # AJOUT: Debug pour vérifier l'accès aux fichiers
    print(f"Détail œuvre: {oeuvre.nom}")
    if oeuvre.media_file:
        print(f"  - Fichier média: {oeuvre.media_file.url} (existe: {os.path.exists(oeuvre.media_file.path)})")
    if oeuvre.pdf_file:
        print(f"  - Fichier PDF: {oeuvre.pdf_file.url} (existe: {os.path.exists(oeuvre.pdf_file.path)})")
    form = FeedbackForm()
    analysis = None
    rating_list = []
     # Récupérer tous les feedbacks liés à cette œuvre, triés par date décroissante
    feedbacks = oeuvre.feedbacks.all().order_by('-date')
    # --- Feedback Analysis ---
    if(len(feedbacks) > 2):
        analysis = analyze_feedbacks(feedbacks)
        print("analysis: ", analysis)
        # Convert dict to a list of tuples sorted by stars descending
        rating_list = []
        for star in range(5, 0, -1):
            value = analysis["rating_distribution"].get(str(star), 0)
            rating_list.append({"star": star, "value": value})
    
    return render(request, "oeuvres/detail.html", {
        "oeuvre": oeuvre,
        "feedback_form": form,
        "feedbacks": feedbacks,
        "analysis":analysis or {},
        "rating_list": rating_list or []

    })
    

def feedback_add(request, oeuvre_id):
    oeuvre = get_object_or_404(Oeuvre, idOeuvres=oeuvre_id)
    print('request: ', request)

    if request.method == "POST":
        form = FeedbackForm(request.POST)
        if form.is_valid():
            print("form2: ", form)
            try:
                feedback = form.save(commit=False)
                feedback.oeuvre = oeuvre

                if request.user.is_authenticated:
                    feedback.user = request.user
                else:
                    feedback.user_id = 1  # default test user

                feedback.save()
                messages.success(request, f"✅ Merci pour votre évaluation ! Note : {feedback.note}/5")
                return redirect("oeuvre_detail", id=oeuvre.idOeuvres)

            except Exception as e:
                messages.error(request, f"❌ Erreur lors de l'ajout du feedback : {str(e)}")

        # ❗ If the form is invalid: re-render the detail page with errors
        else:
            print("form: ", form)
            # instead of redirect, render the same page with form errors
            return render(request, "oeuvres/detail.html", {"oeuvre": oeuvre, "feedback_form": form})

                
    # If GET: just redirect back to detail page
    return redirect("oeuvre_detail", id=oeuvre.idOeuvres)

def feedback_edit(request, feedback_id):
    feedback = get_object_or_404(Feedback, idFeedback=feedback_id)
    oeuvre = feedback.oeuvre  # Keep reference for redirect

    if request.method == "POST":
        form = FeedbackForm(request.POST, instance=feedback)
        if form.is_valid():
            try:
                updated_feedback = form.save(commit=False)

                # Ensure user cannot change feedback ownership
                if request.user.is_authenticated:
                    updated_feedback.user = request.user
                else:
                    updated_feedback.user_id = 1  # default test user

                updated_feedback.save()
                messages.success(request, f"✅ Votre évaluation a été mise à jour avec succès ! Nouvelle note : {updated_feedback.note}/5")
                return redirect("oeuvre_detail", id=oeuvre.idOeuvres)

            except Exception as e:
                messages.error(request, f"❌ Erreur lors de la mise à jour du feedback : {str(e)}")

        else:
            # If the form is invalid → show the same detail page with errors
            return render(request, "oeuvres/detail.html", {
                "oeuvre": oeuvre,
                "feedback_form": FeedbackForm(),
                "editing": True,  # Optional flag if template needs to differentiate add/edit
            })


def feedback_delete(request, feedback_id):
    feedback = get_object_or_404(Feedback, idFeedback=feedback_id)

    # Optional: only allow the feedback author or admin to delete
    oeuvre_id = feedback.oeuvre.idOeuvres  # Save before deletion
    feedback.delete()
    messages.success(request, "🗑️ Votre feedback a été supprimé avec succès.")

    return redirect("oeuvre_detail", id=oeuvre_id)

def analyze_feedbacks(feedbacks):
    """
    Analyze a list of feedbacks (each having commentaire and note) using Gemini API.
    Returns:
        {
            "avg_rating": float,
            "rating_distribution": {1: x, 2: x, 3: x, 4: x, 5: x},
            "sentiment": {"positive": x, "neutral": x, "negative": x},
            "top_keywords": ["keyword1", "keyword2", ...]
        }
    """
    # ✅ Configure Gemini client
    genai.configure(api_key='AIzaSyBv8eljvspAjOKsTEyLFyjNHeEgjwOenJc')
    model = genai.GenerativeModel("gemini-2.5-flash")

    # Prepare data for prompt
    feedback_texts = [
        f"Note: {fb.note}/5 | Commentaire: {fb.commentaire}" for fb in feedbacks
    ]
    feedback_data = "\n".join(feedback_texts)

    # 🧠 Build a strong analysis prompt
    prompt = f"""
    You are an expert data analyst specialized in feedback interpretation.
    Analyze the following feedbacks for an artwork. For each feedback, both a rating (1–5) and a comment are provided.
    Return a structured JSON with:
    - "avg_rating": the average of all ratings (as a number rounded to 2 decimals)
    - "rating_distribution": the percentage of feedbacks for each star (keys 1 to 5)
    - "sentiment": percentages of positive, neutral, and negative feedbacks based on text tone
    - "top_keywords": the 5 most frequent meaningful words found in the comments (in lowercase)

    Here are the feedbacks:
    {feedback_data}

    Respond **only** with a valid JSON in this format don't return the json anntotation on the top and in the bottom:
    {{
        "avg_rating": 4.2,
        "rating_distribution": {{"1": 5, "2": 10, "3": 15, "4": 35, "5": 35}},
        "sentiment": {{"positive": 80, "neutral": 15, "negative": 5}},
        "top_keywords": ["color", "emotion", "digital", "beautiful", "composition"]
    }}
    """

    # ⚡ Generate the response
    response = model.generate_content(prompt)

    # 🧩 Parse response text
    try:
        import json
        response_text = response.text
        lines = response_text.strip().splitlines()
        if len(lines) > 2:
            cleaned_text = "\n".join(lines[1:-1])
            result = json.loads(cleaned_text)
    except Exception:
        print("⚠️ Gemini returned invalid JSON. Raw output:")
        print(response.text)
        result = {
            "avg_rating": 0,
            "rating_distribution": {i: 0 for i in range(1, 6)},
            "sentiment": {"positive": 0, "neutral": 0, "negative": 0},
            "top_keywords": [],
        }

    return result

def logout_view(request):
    if request.method == 'POST':
        # Clear all session data
        request.session.flush()
        messages.success(request, "You have been successfully logged out.")
        return redirect('login')
    else:
        # If someone tries to GET the logout page, redirect to home
        return redirect('login')
 

 
from django.contrib.auth.decorators import login_required

def add_to_cart(request, id_oeuvre):
    oeuvre = get_object_or_404(Oeuvre, idOeuvres=id_oeuvre)
    cart = request.session.get('cart', [])

    # ✅ Vérifie ton propre système de connexion (session user_id)
    user_id = request.session.get('user_id')

    if user_id:  # utilisateur connecté
        if oeuvre.idOeuvres not in cart:
            cart.append(oeuvre.idOeuvres)
            request.session['cart'] = cart
            request.session.modified = True
        return redirect('panier')

    # ❌ Sinon, redirige vers login
    login_url = reverse('login')
    panier_url = reverse('panier')
    return redirect(f"{login_url}?next={panier_url}")

def panier(request):
    cart = request.session.get('cart', [])
    oeuvres = Oeuvre.objects.filter(idOeuvres__in=cart)
    total = sum(o.prix for o in oeuvres)
    return render(request, 'commandes/panier.html', {'oeuvres': oeuvres, 'total': total})

# ✅ Validation finale de la commande + envoi de mail
def valider_commande(request):
    if request.method == 'POST':
        cart = request.session.get('cart', [])
        oeuvres = Oeuvre.objects.filter(idOeuvres__in=cart)
        total = sum(o.prix for o in oeuvres)

        # ✅ Récupère l'utilisateur connecté depuis ta session personnalisée
        user_id = request.session.get('user_id')

        if not user_id:
            # Si l'utilisateur n'est pas connecté → rediriger vers la connexion
            login_url = reverse('login')
            panier_url = reverse('panier')
            return redirect(f"{login_url}?next={panier_url}")

        # ✅ Création de la commande liée au bon utilisateur
        commande = Commande.objects.create(
            user_id=user_id,
            prixTotal=total,
            typeCommande=request.POST.get('typeCommande'),
            modePaiement=request.POST.get('modePaiement'),
            lieu=request.POST.get('lieu'),
        )
        commande.oeuvres.set(oeuvres)

        # ✅ Vider le panier après la commande
        request.session['cart'] = []
        request.session.modified = True

        # ✅ Confirmation
        return render(request, 'commandes/confirmation.html', {'commande': commande})

    return redirect('panier')


def remove_from_cart(request, id_oeuvre):
    cart = request.session.get('cart', [])
    if id_oeuvre in cart:
        cart.remove(id_oeuvre)
        request.session['cart'] = cart
        request.session.modified = True
    return redirect('panier')


def commandelist(request):
    # On récupère toutes les commandes avec leurs œuvres et utilisateur liés
    commandes = Commande.objects.select_related('user').prefetch_related('oeuvres').all()
    return render(request, 'commandes/commandelist.html', {'commandes': commandes})


def event_detail(request, id):
    """Détail d'un événement pour le frontoffice"""
    event = get_object_or_404(Event, idEvent=id)
    
    # Récupérer les œuvres associées à l'événement
    oeuvres_event = event.oeuvres.all()
    
    # Compter les œuvres par catégorie
    oeuvres_stats = {
        'image': oeuvres_event.filter(categorie='image').count(),
        'video': oeuvres_event.filter(categorie='video').count(),
        'musique': oeuvres_event.filter(categorie='musique').count(),
        'sculpture': oeuvres_event.filter(categorie='sculpture').count(),
        'mosaique': oeuvres_event.filter(categorie='mosaique').count(),
    }
    
    # AJOUT: Prendre un échantillon d'œuvres pour la galerie (6 maximum)
    oeuvres_sample = oeuvres_event[:6]
    
    # AJOUT: Debug pour vérifier les médias
    for oeuvre in oeuvres_sample:
        if oeuvre.media_file:
            print(f"Œuvre '{oeuvre.nom}': {oeuvre.media_file.url}")
        else:
            print(f"Œuvre '{oeuvre.nom}': PAS DE FICHIER MÉDIA")
    
    context = {
        'event': event,
        'oeuvres_stats': oeuvres_stats,
        'oeuvres_sample': oeuvres_sample,  # AJOUT: Œuvres pour la galerie
        'oeuvres_count': oeuvres_event.count(),  # AJOUT: Nombre total d'œuvres
    }
    return render(request, 'event/detail_event.html', context)

# Dans frontoffice/views.py, ajoutez ces fonctions
def participer_event(request, id):
    """Permet de participer à un événement"""
    event = get_object_or_404(Event, idEvent=id)
    
    if request.method == 'POST':
        # Vérifications
        if event.est_termine:
            messages.error(request, "Cet événement est déjà terminé.")
            return redirect('event_list')
        
        if event.est_complet:
            messages.error(request, "Désolé, cet événement est complet.")
            return redirect('event_list')
        
        # Réserver une place
        try:
            if event.tickets_restants > 0:
                event.tickets_vendus += 1
                event.save()
                messages.success(request, f"Félicitations ! Vous participez maintenant à '{event.titre}'")
            else:
                messages.error(request, "Plus de places disponibles.")
        except Exception as e:
            messages.error(request, "Erreur lors de la réservation.")
            print(f"Erreur: {e}")
        
        return redirect('event_list')
    
    # Si GET, afficher la popup de confirmation
    return render(request, 'event/participation_modal.html', {'event': event})

def event_list(request):
    """Liste des événements pour le frontoffice"""
    events = Event.objects.all().order_by('-date_debut')
    
    # Filtrage par type - pour champ texte libre
    event_type = request.GET.get('type')
    if event_type and event_type != '':
        events = events.filter(type__icontains=event_type)
    
    context = {
        'events': events,
        'current_type': event_type,
    }
    return render(request, 'event/list_event.html', context)



# Dans views.py
def rate_event_ai(request, id):
    """Génère un rating IA pour un événement - SANS SAUVEGARDE"""
    event = get_object_or_404(Event, idEvent=id)
    
    try:
        # Appel au service IA - TOUJOURS une nouvelle analyse
        ai_service = EventAnalysisService()
        analysis_result = ai_service.analyze_event(event)
        
        # NE PAS sauvegarder en base - retourner directement
        return JsonResponse({
            'success': True,
            'rating': {
                'score': analysis_result['score'],
                'confidence': analysis_result['confidence'],
                'analysis': analysis_result['overall_analysis'],
                'criteria_breakdown': analysis_result['criteria_breakdown'],
                'created_at': timezone.now().strftime("%d/%m/%Y %H:%M")
            }
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': f"Erreur lors de l'analyse IA: {str(e)}"
        }, status=500)

def get_event_rating(request, id):
    """Récupère le rating IA d'un événement - TOUJOURS faux pour forcer nouvelle analyse"""
    return JsonResponse({'exists': False})  # ← TOUJOURS retourner false
    
def forgot_password_view(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        try:
            user = User.objects.get(email=email)
            # Générer un token unique
            token = get_random_string(length=32)
            PasswordResetToken.objects.create(user=user, token=token)
            
            # Lien de réinitialisation
            reset_link = request.build_absolute_uri(f"/reset-password/{token}/")
            
            # Envoi email
            send_mail(
                subject="Réinitialisation de votre mot de passe",
                message=f"Bonjour {user.prenom},\n\nCliquez sur ce lien pour réinitialiser votre mot de passe : {reset_link}\n\nCe lien expire dans 1h.",
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[email],
                fail_silently=False,
            )
            messages.success(request, "Un lien de réinitialisation a été envoyé à votre email.")
            return redirect('login')
        except User.DoesNotExist:
            messages.error(request, "Aucun utilisateur trouvé avec cet email.")
    
    return render(request, 'forgot_password.html')



def reset_password_view(request, token):
    try:
        reset_token = PasswordResetToken.objects.get(token=token)
        if not reset_token.is_valid():
            messages.error(request, "Le lien a expiré.")
            if reset_token.id:
                reset_token.delete()  # ✅ seulement si sauvegardé
            return redirect('forgot_password')  # 🔁 redirige vers la page d'envoi de lien
    except PasswordResetToken.DoesNotExist:
        messages.error(request, "Lien invalide.")
        return redirect('forgot_password')  # 🔁 idem ici

    if request.method == 'POST':
        new_password = request.POST.get('motDePasse')
        confirm_password = request.POST.get('confirmMotDePasse')

        if new_password != confirm_password:
            messages.error(request, "Les mots de passe ne correspondent pas.")
            return redirect(request.path)

        # Mise à jour du mot de passe
        user = reset_token.user
        user.motDePasse = make_password(new_password)
        user.save()

        # Supprimer le token après réinitialisation
        if reset_token.id:
            reset_token.delete()

        messages.success(request, "Votre mot de passe a été réinitialisé avec succès.")
        return redirect('login')

    return render(request, 'reset_password.html', {'token': token})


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
                return redirect('user_profile')
        elif 'change_password' in request.POST:
            profile_form = ProfileUpdateForm(instance=user, user=user)
            password_form = PasswordChangeForm(request.POST, user=user)
            print('change password :', password_form)
            print('nouveau_mot_de_passe1: ', password_form.cleaned_data['nouveau_mot_de_passe'])
            print('ancien_mot_de_passe1: ', password_form.cleaned_data['ancien_mot_de_passe'])
            if password_form.is_valid():
                user.motDePasse = make_password(password_form.cleaned_data['nouveau_mot_de_passe'])
                user.save()
                messages.success(request, "Mot de passe modifié avec succès.")
                return redirect('user_profile')
            else:
                print('nouveau_mot_de_passe2: ', password_form.cleaned_data['nouveau_mot_de_passe'])
                print('ancien_mot_de_passe2: ', password_form.cleaned_data['ancien_mot_de_passe'])
                print('confirmer_mot_de_passe2: ', password_form.cleaned_data['confirmer_mot_de_passe'])

    else:
        profile_form = ProfileUpdateForm(instance=user, user=user)
        password_form = PasswordChangeForm(user=user)

    return render(request, 'profile_user.html', {
        'profile_form': profile_form,
        'password_form': password_form,
        'user': user
    })
def commandes_artiste(request):
    # Vérifier que l'utilisateur est connecté
    user_id = request.session.get('user_id')
    if not user_id:
        messages.error(request, "Vous devez être connecté pour voir vos commandes.")
        return redirect('login')

    try:
        user = User.objects.get(idUser=user_id)
    except User.DoesNotExist:
        messages.error(request, "Utilisateur introuvable.")
        return redirect('login')

    # Vérifier que l'utilisateur est artiste
    if user.role != 'artiste':
        messages.error(request, "Seuls les artistes peuvent accéder à cette page.")
        return redirect('index')

    # Récupérer toutes les commandes contenant au moins une œuvre de cet artiste
    commandes = Commande.objects.filter(
        oeuvres__auteur=user
    ).distinct().select_related('user').prefetch_related('oeuvres')

    context = {
        'commandes': commandes,
    }
    return render(request, 'commandes/commandes_artiste.html', context)



from openai import OpenAI

client = OpenAI(api_key=settings.OPENAI_API_KEY)

client = OpenAI(api_key=settings.OPENAI_API_KEY)

def chat_trends(request):
    response_text = None

    if request.method == "POST":
        question = request.POST.get("question")
        print("✅ POST reçu")
        print("Question :", question)

        ai_response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "Tu es un expert des tendances de design et de couleurs."},
                {"role": "user", "content": question}
            ]
        )
        response_text = ai_response.choices[0].message.content
        print("Réponse IA :", response_text)

    return render(request, "chat/home.html", {"response": response_text})
