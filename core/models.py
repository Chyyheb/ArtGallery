from django.db import models
import os
import uuid
from datetime import datetime, timedelta
from django.utils import timezone

# Create your models here.


class User(models.Model):
    idUser = models.AutoField(primary_key=True)
    nom = models.CharField(max_length=100)
    prenom = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    motDePasse = models.CharField(max_length=255)
    role = models.CharField(max_length=50, choices=[
        ('client', 'Client'),
        ('admin', 'Admin'),
        ('artiste', 'Artiste'),
    ])
    telephone = models.CharField(max_length=20, blank=True, null=True)
    dateInscription = models.DateField(auto_now_add=True)

    def __str__(self):
        return f"{self.nom} {self.prenom}"


class Oeuvre(models.Model):
    idOeuvres = models.AutoField(primary_key=True)
    nom = models.CharField(max_length=200)
    description = models.TextField(blank=True, null=True)
    date_creation = models.DateField(auto_now_add=True)
    prix = models.FloatField()
    auteur = models.ForeignKey(User, on_delete=models.CASCADE, related_name="oeuvres")
    
    CATEGORIE_CHOICES = (
        ('image', 'Image'),
        ('video', 'Vidéo'),
        ('musique', 'Musique'),
        ('mosaique', 'Mosaïque'),
        ('sculpture', 'Sculpture'),
    )
    categorie = models.CharField(
        max_length=15,
        choices=CATEGORIE_CHOICES,
        default='image'
    )
    
    METHODE_CREATION_CHOICES = (
        ('ia', 'Généré par IA'),
        ('upload', 'Upload Classique'),
    )
    methode_creation = models.CharField(
        max_length=10,
        choices=METHODE_CREATION_CHOICES,
        default='upload'
    )
    
    # Fichier média principal (audio, vidéo, image)
    media_file = models.FileField(
        upload_to='oeuvre_media/',
        null=True,
        blank=True,
        verbose_name="Fichier média principal"
    )

    # NOUVEAU : Fichier PDF pour les œuvres musicales (partitions, lyrics, etc.)
    pdf_file = models.FileField(
        upload_to='oeuvre_pdf/',
        null=True,
        blank=True,
        verbose_name="Document PDF (partitions, lyrics)",
        help_text="Téléchargez un PDF pour les œuvres musicales (partitions, lyrics, notes)"
    )

    # Pour les œuvres générées par IA, stocker le prompt
    prompt_ia = models.TextField(
        blank=True, 
        null=True,
        verbose_name="Prompt IA"
    )
    
    def __str__(self):
        return self.nom
    
    @property
    def has_pdf(self):
        """Vérifie si l'œuvre a un fichier PDF"""
        return bool(self.pdf_file)
    
    @property
    def pdf_filename(self):
        """Retourne le nom du fichier PDF"""
        if self.pdf_file:
            return os.path.basename(self.pdf_file.name)
        return None


# Dans core/models.py
# Dans core/models.py - Classe Event
class Event(models.Model):
    idEvent = models.AutoField(primary_key=True)
    titre = models.CharField(max_length=200)
    description = models.TextField(blank=True, null=True)
    type = models.CharField(max_length=100, blank=True, null=True)
    date_debut = models.DateField(null=True, blank=True)
    date_fin = models.DateField(null=True, blank=True)
    lieu = models.CharField(max_length=255, blank=True, null=True)
    
    # NOUVEAUX CHAMPS POUR LA PARTICIPATION
    prix = models.FloatField(default=0.0, verbose_name="Prix de l'événement (0 = gratuit)")
    nombre_tickets = models.IntegerField(default=0, verbose_name="Nombre de tickets disponibles")
    tickets_vendus = models.IntegerField(default=0, verbose_name="Tickets vendus")
    
    # --- 🎨 Liaison avec les œuvres exposées ---
    oeuvres = models.ManyToManyField(
        Oeuvre,
        blank=True,
        related_name="events",
        verbose_name="Œuvres associées"
    )

    # --- 👤 Créateur ou organisateur ---
    createur = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="events",
        verbose_name="Créateur de l'événement",
        null=True,
        blank=True
    )

    # --- 🧠 Champs IA facultatifs ---
    tags_ia = models.JSONField(blank=True, null=True, verbose_name="Mots-clés IA")
    resume_ia = models.TextField(blank=True, null=True, verbose_name="Résumé automatique")

    # --- 📅 Métadonnées ---
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(default=timezone.now)

    # --- Champs IA ---
    ai_recommended_oeuvres = models.JSONField(
        blank=True, null=True,
        verbose_name="Recommandations IA (liste d'objets {id,nom,score})"
    )
    ai_recommendation_at = models.DateTimeField(
        null=True, blank=True, verbose_name="Date recommandation IA"
    )
    ai_recommendation_version = models.CharField(
        max_length=80, blank=True, null=True, verbose_name="Version modèle IA"
    )

    def save_ai_recommendations(self, suggestions: list, version: str = None):
        """
        suggestions = [{'id': <idOeuvres>, 'nom': 'Titre', 'score': 0.85}, ...]
        """
        self.ai_recommended_oeuvres = suggestions
        self.ai_recommendation_at = timezone.now()
        if version:
            self.ai_recommendation_version = version
        self.save(update_fields=['ai_recommended_oeuvres', 'ai_recommendation_at', 'ai_recommendation_version'])

    def apply_ai_recommendations(self, accept_ids: list):
        """Applique les recommandations acceptées (liste d'idOeuvres)."""
        if not accept_ids:
            return
        qs = Oeuvre.objects.filter(idOeuvres__in=accept_ids)
        self.oeuvres.set(qs)
        self.save()

    class Meta:
        ordering = ['-date_debut']
        verbose_name = "Événement"
        verbose_name_plural = "Événements"

    def __str__(self):
        return self.titre

    @property
    def duree(self):
        """Retourne la durée de l'événement en jours"""
        if self.date_fin:
            return (self.date_fin - self.date_debut).days
        return 0

    @property
    def tickets_restants(self):
        """Retourne le nombre de tickets restants"""
        return max(0, self.nombre_tickets - self.tickets_vendus)

    @property
    def est_complet(self):
        """Vérifie si l'événement est complet"""
        return self.tickets_restants <= 0

    @property
    def est_gratuit(self):
        """Vérifie si l'événement est gratuit"""
        return self.prix == 0

    @property
    def est_termine(self):
        """Vérifie si l'événement est terminé"""
        if self.date_fin:
            return self.date_fin < timezone.now().date()
        return False

    @property
    def peut_participer(self):
        """Vérifie si on peut encore participer à l'événement"""
        return not self.est_termine and not self.est_complet

    @property
    def taux_remplissage(self):
        """Retourne le taux de remplissage en pourcentage"""
        if self.nombre_tickets == 0:
            return 0
        return (self.tickets_vendus / self.nombre_tickets) * 100

    @property
    def taux_participation(self):
        """Retourne le taux de participation (alias pour taux_remplissage)"""
        return self.taux_remplissage

  # --- TestAI ---

class Commande(models.Model):
    idCommande = models.AutoField(primary_key=True)
    prixTotal = models.FloatField()
    typeCommande = models.CharField(max_length=100)
    modePaiement = models.CharField(max_length=100)
    lieu = models.CharField(max_length=255)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="commandes")
    oeuvres = models.ManyToManyField(Oeuvre, related_name="commandes")
    dateCommande = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Commande {self.idCommande} - {self.user.nom}"


class Feedback(models.Model):
    idFeedback = models.AutoField(primary_key=True)
    commentaire = models.TextField(blank=True, null=True)
    note = models.IntegerField(choices=[(i, i) for i in range(1, 6)])
    date = models.DateField(auto_now_add=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="feedbacks")
    oeuvre = models.ForeignKey(Oeuvre, on_delete=models.CASCADE, related_name="feedbacks")

    def __str__(self):
        return f"Feedback {self.note}/5 - {self.user.nom}"
    
class PasswordResetToken(models.Model):
        id = models.AutoField(primary_key=True)  # ✅ obligatoire pour Djongo
        user = models.ForeignKey(User, on_delete=models.CASCADE)
        token = models.CharField(max_length=255, unique=True)
        created_at = models.DateTimeField(auto_now_add=True)

        def is_valid(self):
            # souvent un truc du genre
            return (timezone.now() - self.created_at).seconds < 3600  # 1 heure
