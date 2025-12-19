from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from core.models import Event, Oeuvre, User
from .forms import EventForm
import os

# Ajoutez cet import au début du fichier
try:
    from core.ai_utils import generate_recommended_oeuvres
except ImportError as e:
    print(f"❌ Erreur d'importation: {e}")
    # Définir une fonction de secours si l'import échoue
    def generate_recommended_oeuvres(event, max_results=6):
        return [], "import-error"

def event_list(request):
    """Liste tous les événements"""
    events = Event.objects.all().order_by('-date_debut')
    
    # Filtrage par type - pour champ texte libre
    event_type = request.GET.get('type')
    if event_type and event_type != '':
        events = events.filter(type__icontains=event_type)
    
    context = {
        'events': events,
        'current_type': event_type,
    }
    return render(request, 'event/list.html', context)

def event_detail(request, id):
    """Voir les détails d'un événement"""
    event = get_object_or_404(Event, idEvent=id)
    
    # Compter les œuvres par catégorie
    oeuvres_stats = {
        'image': event.oeuvres.filter(categorie='image').count(),
        'video': event.oeuvres.filter(categorie='video').count(),
        'musique': event.oeuvres.filter(categorie='musique').count(),
        'sculpture': event.oeuvres.filter(categorie='sculpture').count(),
        'mosaique': event.oeuvres.filter(categorie='mosaique').count(),
    }
    
    context = {
        'event': event,
        'oeuvres_stats': oeuvres_stats,
    }
    return render(request, 'event/detail.html', context)
def event_create(request):
    """Créer un nouvel événement"""
    if request.method == 'POST':
        form = EventForm(request.POST, request.FILES)
        if form.is_valid():
            try:
                event = form.save(commit=False)
                event.createur_id = 1
                event.save()
                
                # IMPORTANT: Sauvegarder d'abord les relations ManyToMany du formulaire
                form.save_m2m()
                
                # Si l'option IA est cochée, générer des suggestions
                selection_method = form.cleaned_data.get('selection_method')
                auto_suggest = form.cleaned_data.get('auto_suggest')
                
                print(f"🔍 Configuration IA:")
                print(f"   Mode sélection: {selection_method}")
                print(f"   Auto-suggest: {auto_suggest}")
                
                if selection_method == 'ai' or auto_suggest:
                    try:
                        from core.ai_utils import generate_recommended_oeuvres
                        
                        suggestions, version = generate_recommended_oeuvres(event, max_results=8)
                        
                        print(f"🎨 Résultats IA:")
                        print(f"   Suggestions: {suggestions}")
                        print(f"   Nombre: {len(suggestions)}")
                        
                        if suggestions:
                            # CRITIQUE: Appliquer IMMÉDIATEMENT si mode IA
                            if selection_method == 'ai':
                                print("🚀 MODE IA - Application automatique des suggestions")
                                accept_ids = [s['id'] for s in suggestions if s.get('id')]
                                
                                if accept_ids:
                                    from core.models import Oeuvre
                                    oeuvres_to_add = Oeuvre.objects.filter(idOeuvres__in=accept_ids)
                                    
                                    # AJOUTER les œuvres à l'événement
                                    for oeuvre in oeuvres_to_add:
                                        event.oeuvres.add(oeuvre)
                                    
                                    print(f"✅ {oeuvres_to_add.count()} œuvres ajoutées à l'événement")
                                    print(f"   Œuvres ajoutées: {[o.nom for o in oeuvres_to_add]}")
                                    
                                    # Sauvegarder les recommandations pour référence
                                    if hasattr(event, 'save_ai_recommendations'):
                                        event.save_ai_recommendations(suggestions, version=version)
                                    
                                    messages.success(request, f'Événement créé avec {len(accept_ids)} œuvre(s) suggérée(s) par IA!')
                                else:
                                    messages.warning(request, 'Événement créé, mais aucune suggestion valide.')
                            
                            else:  # Mode manuel avec auto-suggest
                                print("💡 MODE MANUEL - Sauvegarde des suggestions pour validation")
                                if hasattr(event, 'save_ai_recommendations'):
                                    event.save_ai_recommendations(suggestions, version=version)
                                    messages.success(request, f'Événement créé avec {len(suggestions)} suggestion(s) IA (à valider)!')
                                else:
                                    # Fallback
                                    event.tags_ia = {'ai_suggestions': suggestions, 'ai_version': version}
                                    event.save()
                                    messages.success(request, f'Événement créé avec {len(suggestions)} suggestion(s) IA!')
                        else:
                            messages.warning(request, 'Événement créé, mais aucune suggestion IA générée.')
                            
                    except Exception as e:
                        print(f"❌ Erreur IA: {e}")
                        import traceback
                        traceback.print_exc()
                        messages.warning(request, f'Événement créé, mais erreur IA: {str(e)}')
                else:
                    messages.success(request, f'Événement "{event.titre}" créé avec succès!')
                
                return redirect('event:list')
                
            except Exception as e:
                messages.error(request, f'Erreur lors de la création: {str(e)}')
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"{form.fields[field].label}: {error}")
    else:
        form = EventForm()
    
    context = {'form': form}
    return render(request, 'event/create.html', context)
def event_edit(request, id):
    """Modifier un événement existant"""
    event = get_object_or_404(Event, idEvent=id)
    
    if request.method == 'POST':
        form = EventForm(request.POST, request.FILES, instance=event)
        if form.is_valid():
            try:
                event = form.save(commit=False)
                event.save()
                
                # IMPORTANT: Sauvegarder les relations ManyToMany
                form.save_m2m()
                
                # Gestion de l'IA comme dans la création
                selection_method = form.cleaned_data.get('selection_method')
                auto_suggest = form.cleaned_data.get('auto_suggest')
                
                print(f"🔍 Configuration IA (Édition):")
                print(f"   Mode sélection: {selection_method}")
                print(f"   Auto-suggest: {auto_suggest}")
                print(f"   Événement: {event.titre}")
                
                if selection_method == 'ai' or auto_suggest:
                    try:
                        from core.ai_utils import generate_recommended_oeuvres
                        
                        suggestions, version = generate_recommended_oeuvres(event, max_results=8)
                        
                        print(f"🎨 Résultats IA (Édition):")
                        print(f"   Suggestions: {suggestions}")
                        print(f"   Nombre: {len(suggestions)}")
                        
                        if suggestions:
                            # CRITIQUE: Appliquer IMMÉDIATEMENT si mode IA
                            if selection_method == 'ai':
                                print("🚀 MODE IA - Application automatique des suggestions")
                                accept_ids = [s['id'] for s in suggestions if s.get('id')]
                                
                                if accept_ids:
                                    from core.models import Oeuvre
                                    oeuvres_to_add = Oeuvre.objects.filter(idOeuvres__in=accept_ids)
                                    
                                    # VIDER les œuvres existantes et AJOUTER les nouvelles
                                    event.oeuvres.clear()
                                    for oeuvre in oeuvres_to_add:
                                        event.oeuvres.add(oeuvre)
                                    
                                    print(f"✅ {oeuvres_to_add.count()} œuvres ajoutées à l'événement")
                                    print(f"   Œuvres ajoutées: {[o.nom for o in oeuvres_to_add]}")
                                    
                                    # Sauvegarder les recommandations pour référence
                                    if hasattr(event, 'save_ai_recommendations'):
                                        event.save_ai_recommendations(suggestions, version=version)
                                    
                                    messages.success(request, f'Événement modifié avec {len(accept_ids)} œuvre(s) suggérée(s) par IA!')
                                else:
                                    messages.warning(request, 'Événement modifié, mais aucune suggestion valide.')
                            
                            else:  # Mode manuel avec auto-suggest
                                print("💡 MODE MANUEL - Sauvegarde des suggestions pour validation")
                                if hasattr(event, 'save_ai_recommendations'):
                                    event.save_ai_recommendations(suggestions, version=version)
                                    messages.success(request, f'Événement modifié avec {len(suggestions)} suggestion(s) IA (à valider)!')
                                else:
                                    # Fallback
                                    event.tags_ia = {'ai_suggestions': suggestions, 'ai_version': version}
                                    event.save()
                                    messages.success(request, f'Événement modifié avec {len(suggestions)} suggestion(s) IA!')
                        else:
                            messages.warning(request, 'Événement modifié, mais aucune suggestion IA générée.')
                            
                    except Exception as e:
                        print(f"❌ Erreur IA (Édition): {e}")
                        import traceback
                        traceback.print_exc()
                        messages.warning(request, f'Événement modifié, mais erreur IA: {str(e)}')
                else:
                    messages.success(request, f'Événement "{event.titre}" modifié avec succès!')
                
                return redirect('event:list')
                
            except Exception as e:
                messages.error(request, f'Erreur lors de la modification: {str(e)}')
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"{form.fields[field].label}: {error}")
    else:
        form = EventForm(instance=event)
    
    context = {'form': form, 'event': event}
    return render(request, 'event/edit.html', context)

def event_delete(request, id):
    """Supprimer un événement"""
    event = get_object_or_404(Event, idEvent=id)
    
    if request.method == 'POST':
        try:
            titre = event.titre
            event.delete()
            messages.success(request, f'Événement "{titre}" supprimé avec succès!')
        except Exception as e:
            messages.error(request, f'Erreur lors de la suppression: {str(e)}')
    
    return redirect('event:list')

def event_suggest_oeuvres(request, id):
    """
    Génère des suggestions IA et les sauvegarde dans event.ai_recommended_oeuvres
    (preview). Ne modifie pas event.oeuvres — l'admin doit valider ensuite.
    """
    event = get_object_or_404(Event, idEvent=id)
    if request.method != 'POST':
        messages.error(request, "Méthode non autorisée.")
        return redirect('event:detail', id=id)

    try:
        # Utilisez la fonction importée
        suggestions, version = generate_recommended_oeuvres(event, max_results=8)
        # Sauvegarde les recommandations pour affichage / audit
        event.save_ai_recommendations(suggestions, version=version)
        messages.success(request, f"{len(suggestions)} suggestions IA générées. Vérifie-les et applique celles que tu veux.")
    except Exception as e:
        messages.error(request, f"Erreur lors de la génération IA : {e}")

    # Redirige vers la page d'édition où les suggestions seront affichées pour validation
    return redirect('event:edit', id=id)

def event_apply_suggestions(request, id):
    """
    Applique les suggestions sélectionnées (accept_ids provenant d'un POST).
    attend accept_ids comme '1,2,3' ou liste.
    """
    event = get_object_or_404(Event, idEvent=id)
    if request.method != 'POST':
        messages.error(request, "Méthode non autorisée.")
        return redirect('event:edit', id=id)

    accept = request.POST.get('accept_ids')
    if not accept:
        messages.error(request, "Aucune suggestion sélectionnée.")
        return redirect('event:edit', id=id)

    try:
        if isinstance(accept, str):
            accept_ids = [int(x) for x in accept.split(',') if x.strip().isdigit()]
        elif isinstance(accept, list):
            accept_ids = [int(x) for x in accept]
        else:
            accept_ids = []

        # Vérifier qu'il y a des ids valides
        if not accept_ids:
            messages.warning(request, "Aucun ID valide fourni.")
            return redirect('event:edit', id=id)

        # Appliquer (remplace les oeuvres actuelles par les suggestions sélectionnées)
        event.apply_ai_recommendations(accept_ids)
        messages.success(request, f"{len(accept_ids)} œuvres appliquées à l'événement.")
    except Exception as e:
        messages.error(request, f"Erreur lors de l'application : {e}")

    return redirect('event:edit', id=id)

# event/views.py - Ajoutez cette vue temporairement
def test_ia(request):
    """Vue de test pour l'IA"""
    from core.ai_utils import generate_recommended_from_data
    
    # Données de test
    test_data = {
        'titre': 'Exposition Art Moderne',
        'description': 'Une magnifique exposition présentant des œuvres contemporaines et modernes',
        'type': 'exposition',
        'lieu': 'Galerie Parisienne'
    }
    
    suggestions, version = generate_recommended_from_data(test_data, max_results=8)
    
    context = {
        'test_data': test_data,
        'suggestions': suggestions,
        'version': version,
        'suggestions_count': len(suggestions)
    }
    
    return render(request, 'event/test_ia.html', context)