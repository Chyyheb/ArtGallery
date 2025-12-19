from django import forms
from core.models import User
from django.contrib.auth.hashers import  check_password


class ProfileUpdateForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['nom', 'prenom', 'email', 'telephone']

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if User.objects.filter(email=email).exclude(pk=self.user.pk).exists():
            raise forms.ValidationError("Cet email est déjà utilisé par un autre compte.")
        return email


class PasswordChangeForm(forms.Form):
    ancien_mot_de_passe = forms.CharField(widget=forms.PasswordInput(attrs={'placeholder': 'Ancien mot de passe'}))
    nouveau_mot_de_passe = forms.CharField(widget=forms.PasswordInput(attrs={'placeholder': 'Nouveau mot de passe'}))
    confirmer_mot_de_passe = forms.CharField(widget=forms.PasswordInput(attrs={'placeholder': 'Confirmer mot de passe'}))

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned_data = super().clean()
        ancien = cleaned_data.get('ancien_mot_de_passe')
        nouveau = cleaned_data.get('nouveau_mot_de_passe')
        confirmer = cleaned_data.get('confirmer_mot_de_passe')

        if not check_password(ancien, self.user.motDePasse):
            raise forms.ValidationError("L'ancien mot de passe est incorrect.")

        if nouveau != confirmer:
            raise forms.ValidationError("Les nouveaux mots de passe ne correspondent pas.")

        return cleaned_data