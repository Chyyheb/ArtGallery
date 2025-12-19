# forms.py
from django import forms
from core.models import User
from django.core.validators import MinLengthValidator, MaxLengthValidator, RegexValidator
from django.contrib.auth.hashers import make_password, check_password
    

class RegisterForm(forms.ModelForm):
    confirmPassword = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
        label="Confirm Password"
    )
    terms = forms.BooleanField(
        required=True,
        error_messages={'required': 'You must agree to the terms and conditions.'}
    )
    
    
    class Meta:
        model = User
        fields = ['nom', 'prenom', 'email', 'motDePasse', 'role', 'telephone']
        widgets = {
            'nom': forms.TextInput(attrs={'class': 'form-control'}),
            'prenom': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'motDePasse': forms.PasswordInput(attrs={'class': 'form-control'}),
            'telephone': forms.TextInput(attrs={'class': 'form-control'}),
            'role': forms.Select(attrs={'class': 'form-control'}),
        }
        labels = {
            'nom': 'Last Name',
            'prenom': 'First Name',
            'email': 'Email Address',
            'motDePasse': 'Password',
            'telephone': 'Phone Number',
        }
        error_messages = {
            'prenom': {
                'required': 'First name is required.',
                'max_length': 'First name cannot exceed 100 characters.',
                'min_length': 'First name must contain at least 2 characters.'
            },
            'nom': {
                'required': 'Last name is required.',
                'max_length': 'Last name cannot exceed 100 characters.',
                'min_length': 'Last name must contain at least 2 characters.'
            },
            'email': {
                'required': 'Email is required.',
                'invalid': 'Enter a valid email address.',
                'unique': 'This email is already registered.'
            },
            'motDePasse': {
                'required': 'Password is required.',
                'min_length': 'Password must contain at least 8 characters.',
                'max_length': 'Password cannot exceed 255 characters.'
            },
            'role': {
                'required': 'Please select a role.'
            }
        }

    # Validators
    prenom = forms.CharField(
        required=True,
        validators=[MinLengthValidator(2), MaxLengthValidator(100)],
        error_messages={
            'required': 'First name is required.',
            'min_length': 'First name must contain at least 2 characters.',
            'max_length': 'First name cannot exceed 100 characters.'
        }
    )

    nom = forms.CharField(
        required=True,
        validators=[MinLengthValidator(2), MaxLengthValidator(100)],
        error_messages={
            'required': 'Last name is required.',
            'min_length': 'Last name must contain at least 2 characters.',
            'max_length': 'Last name cannot exceed 100 characters.'
        }
    )

    email = forms.EmailField(
        required=True,
        error_messages={
            'required': 'Email is required.',
            'invalid': 'Please enter a valid email address.'
        }
    )

    motDePasse = forms.CharField(
        required=True,
        widget=forms.PasswordInput(),
        validators=[MinLengthValidator(8), MaxLengthValidator(255)],
        error_messages={
            'required': 'Password is required.',
            'min_length': 'Password must contain at least 8 characters.',
            'max_length': 'Password cannot exceed 255 characters.'
        }
    )

    telephone = forms.CharField(
        required=False,
        validators=[
            RegexValidator(r'^\+?\d{8,20}$', 'Please enter a valid phone number (8–20 digits).')
        ],
        error_messages={
            'required': 'Phone is required.',
            'invalid': 'Phone number format is invalid.'
        }
    )
    
    # Keep all your existing validation methods...
    def clean_prenom(self):
        prenom = self.cleaned_data.get('prenom',"").strip()
        if not prenom:
            raise forms.ValidationError("Le prenom ne peut pas être vide.")
        if len(prenom) < 4:
            raise forms.ValidationError("First name must be at least 4 characters long.")
        return prenom
    
    def clean_nom(self):
        nom = self.cleaned_data.get('nom',"").strip()
        if not nom:
            raise forms.ValidationError("Le commentaire ne peut pas être vide.")
        if len(nom) < 4:
            raise forms.ValidationError("Last name must be at least 4 characters long.")
        return nom
    
    def clean_motDePasse(self):
        password = self.cleaned_data.get('motDePasse')
        # Your password validation rules...
        return password
    
    def clean_telephone(self):
        telephone = self.cleaned_data.get('telephone')
        # Your telephone validation rules...
        return telephone
    
    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('motDePasse')
        confirm_password = cleaned_data.get('confirmPassword')
        
        if password and confirm_password and password != confirm_password:
            raise forms.ValidationError("Passwords do not match.")
        
        return cleaned_data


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