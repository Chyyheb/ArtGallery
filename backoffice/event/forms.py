# event/forms.py
from django import forms
from django.core.exceptions import ValidationError
from core.models import Event, Oeuvre
from datetime import date

class EventForm(forms.ModelForm):
    SELECTION_METHOD_CHOICES = [
        ('manual', 'Sélection manuelle des œuvres'),
        ('ai', 'Suggestion automatique par IA'),
    ]
    
    selection_method = forms.ChoiceField(
        choices=SELECTION_METHOD_CHOICES,
        initial='manual',
        widget=forms.RadioSelect(),
        label="Méthode de sélection des œuvres"
    )
    
    auto_suggest = forms.BooleanField(
        required=False,
        initial=False,
        label="Générer des suggestions IA (mode manuel seulement)",
        help_text="Cochez cette case pour obtenir des suggestions IA tout en gardant le contrôle manuel"
    )

    class Meta:
        model = Event
        fields = [
            'titre', 'description', 'type', 'date_debut', 'date_fin',
            'lieu', 'prix', 'nombre_tickets', 'oeuvres'
        ]
        widgets = {
            'date_debut': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'date_fin': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'oeuvres': forms.CheckboxSelectMultiple(attrs={'class': 'oeuvres-selection'}),
            'prix': forms.NumberInput(attrs={'step': '0.01', 'min': '0', 'class': 'form-control'}),
            'nombre_tickets': forms.NumberInput(attrs={'min': '1', 'class': 'form-control'}),
            'titre': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Titre de votre événement'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Description de votre événement...'}),
            'type': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ex: Exposition, Conférence...'}),
            'lieu': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Lieu de l\'événement'}),
        }
        labels = {
            'prix': "Prix de participation (0 = gratuit)",
            'nombre_tickets': "Nombre de tickets disponibles",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Rendre oeuvres optionnel car il sera géré conditionnellement
        self.fields['oeuvres'].required = False

    def clean_date_debut(self):
        date_debut = self.cleaned_data.get('date_debut')
        if date_debut and date_debut < date.today():
            raise ValidationError("La date de début ne peut pas être dans le passé.")
        return date_debut

    def clean_date_fin(self):
        date_fin = self.cleaned_data.get('date_fin')
        date_debut = self.cleaned_data.get('date_debut')

        if date_fin and date_debut and date_fin < date_debut:
            raise ValidationError("La date de fin doit être postérieure à la date de début.")
        return date_fin

    def clean_prix(self):
        prix = self.cleaned_data.get('prix')
        if prix is not None and prix < 0:
            raise ValidationError("Le prix ne peut pas être négatif.")
        return prix

    def clean_nombre_tickets(self):
        nombre = self.cleaned_data.get('nombre_tickets')
        if nombre is not None and nombre < 1:
            raise ValidationError("Le nombre de tickets doit être d'au moins 1.")
        return nombre

    def clean_oeuvres(self):
        oeuvres = self.cleaned_data.get('oeuvres')
        method = self.cleaned_data.get('selection_method')
        auto_suggest = self.cleaned_data.get('auto_suggest', False)

        # Validation pour la méthode IA - vider la sélection manuelle
        if method == 'ai' and oeuvres and oeuvres.count() > 0:
            raise ValidationError("En mode IA, vous ne pouvez pas sélectionner manuellement des œuvres. Laissez ce champ vide.")
        
        return oeuvres

    def clean(self):
        cleaned_data = super().clean()
        method = cleaned_data.get('selection_method')
        oeuvres = cleaned_data.get('oeuvres')
        auto_suggest = cleaned_data.get('auto_suggest', False)

        # Validation pour la méthode manuelle
        if method == 'manual' and not auto_suggest:
            if not oeuvres or oeuvres.count() == 0:
                self.add_error('oeuvres', "Vous devez sélectionner au moins une œuvre en mode manuel, ou cocher la suggestion IA.")

        return cleaned_data