from django import forms
from core.models import Oeuvre
from core.models import Feedback

from core.models import Commande
class OeuvreForm(forms.ModelForm):
    class Meta:
        model = Oeuvre
        fields = ['nom', 'description', 'prix', 'categorie', 'methode_creation', 'prompt_ia', 'media_file', 'pdf_file']  # AJOUT: 'pdf_file'
        widgets = {
            'nom': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nom de votre œuvre...'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Décrivez votre inspiration, votre vision artistique...'
            }),
            'prix': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': '0.00',
                'step': '0.01',
                'min': '0'
            }),
            'categorie': forms.Select(attrs={'class': 'form-control'}),
            'methode_creation': forms.Select(attrs={'class': 'form-control'}),
            'prompt_ia': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Décrivez en détail ce que vous voulez créer...'
            }),
            'media_file': forms.FileInput(attrs={'class': 'form-control-file'}),
            # AJOUT: Widget pour le champ PDF
            'pdf_file': forms.FileInput(attrs={
                'class': 'form-control-file',
                'accept': '.pdf',  # Restreint aux fichiers PDF
            }),
        }
        labels = {
            'nom': '🎨 Nom de l\'œuvre',
            'description': '📝 Description',
            'prix': '💰 Prix (€)',
            'categorie': '📂 Catégorie',
            'methode_creation': '⚡ Méthode de création',
            'prompt_ia': '🤖 Prompt IA',
            'media_file': '📁 Fichier média',
            # AJOUT: Label pour le PDF
            'pdf_file': '📄 Document PDF (partitions/lyrics)',
        }
        # AJOUT: Texte d'aide pour le PDF
        help_texts = {
            'pdf_file': 'Optionnel - Pour les œuvres musicales uniquement (partitions, lyrics, notes)',
        }

    def clean(self):
        cleaned_data = super().clean()
        methode = cleaned_data.get('methode_creation')
        categorie = cleaned_data.get('categorie')
        prompt_ia = cleaned_data.get('prompt_ia')
        media_file = cleaned_data.get('media_file')
        pdf_file = cleaned_data.get('pdf_file')  # AJOUT: Récupération du fichier PDF
        
        # Validation IA uniquement pour les images
        if methode == 'ia' and categorie != 'image':
            raise forms.ValidationError("La génération IA est disponible uniquement pour les images.")
        
        if methode == 'ia' and not prompt_ia:
            raise forms.ValidationError("Veuillez fournir un prompt pour la génération IA.")
        
        if methode == 'upload' and not media_file and not self.instance.pk:
            raise forms.ValidationError("Veuillez sélectionner un fichier pour l'upload.")
        
        # AJOUT: Validations pour le fichier PDF
        if pdf_file:
            # Vérifier que c'est bien un PDF
            if not pdf_file.name.lower().endswith('.pdf'):
                raise forms.ValidationError({
                    'pdf_file': 'Veuillez télécharger un fichier PDF valide.'
                })
            
            # Vérifier la taille du fichier (5MB max)
            if pdf_file.size > 5 * 1024 * 1024:  # 5MB en bytes
                raise forms.ValidationError({
                    'pdf_file': 'Le fichier PDF ne doit pas dépasser 5MB.'
                })
            
     
        
        return cleaned_data

    # AJOUT: Méthode pour valider spécifiquement le champ PDF
    def clean_pdf_file(self):
        pdf_file = self.cleaned_data.get('pdf_file')
        
        if pdf_file:
            # Vérifications supplémentaires si nécessaire
            # Par exemple, vérifier le type MIME si souhaité
            pass
            
        return pdf_file


class FeedbackForm(forms.ModelForm):
    note = forms.IntegerField(
        required=False,  # allow it to be empty initially
        widget=forms.HiddenInput()
    )
    class Meta:
        model = Feedback
        fields = ["commentaire", "note"]
        widgets = {
            "commentaire": forms.Textarea(attrs={
                "class": "rating-comment",
                "placeholder": "Partagez votre expérience avec cette œuvre...",
                "rows": 3,
            })
        }

    def clean_commentaire(self):
        """Validate the comment field."""
        commentaire = self.cleaned_data.get("commentaire", "").strip()

        if not commentaire:
            raise forms.ValidationError("Le commentaire ne peut pas être vide.")

        if len(commentaire) < 10:
            raise forms.ValidationError("Votre commentaire doit contenir au moins 10 caractères.")

        if len(commentaire) > 500:
            raise forms.ValidationError("Votre commentaire est trop long (max 500 caractères).")

        return commentaire

    def clean_note(self):
        """Ensure the rating is valid."""
        note = self.cleaned_data.get("note")

        if note is None:
            raise forms.ValidationError("Veuillez donner une note à cette œuvre.")

        if not (1 <= note <= 5):
            raise forms.ValidationError("La note doit être comprise entre 1 et 5.")

        return note

    def clean(self):
        """Global validation hook (optional)."""
        cleaned_data = super().clean()
        # Example: prevent duplicate feedbacks by same user on same œuvre (optional)
        # user = self.initial.get("user")
        # oeuvre = cleaned_data.get("oeuvre")
        # if user and oeuvre and Feedback.objects.filter(user=user, oeuvre=oeuvre).exists():
        #     raise forms.ValidationError("Vous avez déjà évalué cette œuvre.")
        return cleaned_data


class CommandeForm(forms.ModelForm):
    class Meta:
        model = Commande
        fields = ['typeCommande', 'modePaiement', 'lieu']
        widgets = {
            'typeCommande': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ex: Livraison'}),
            'modePaiement': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ex: Carte bancaire'}),
            'lieu': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Adresse de livraison'}),
        }
