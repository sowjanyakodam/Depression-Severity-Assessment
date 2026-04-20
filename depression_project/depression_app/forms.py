# detector/forms.py
from django import forms
from django.contrib.auth.models import User
from .models import Feedback
from django.core.exceptions import ValidationError

class RegisterForm(forms.ModelForm):
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
        label="Password"
    )
    confirm_password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
        label="Confirm Password"
    )
    class Meta:
        model = User
        fields = ['username', 'email', 'password']
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
        }

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if User.objects.filter(email=email).exists():
            raise ValidationError("Email already in use.")
        return email

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        confirm_password = cleaned_data.get("confirm_password")

        if password and confirm_password and password != confirm_password:
            self.add_error('confirm_password', "Passwords do not match.")
    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password"])
        if commit:
            user.save()
        return user
class FeedbackForm(forms.ModelForm):
    class Meta:
        model = Feedback
        fields = ['rating', 'message']  # Removed name and email
        widgets = {
            'message': forms.Textarea(attrs={'rows': 4}),
            'rating': forms.Select()
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.get('user')  # Get the logged-in user
        super().__init__(*args, **kwargs)
        
        if user:
            self.instance.name = user.username  # Set the name to the logged-in user's username
            self.instance.email = user.email  # Set the email to the logged-in user's email

    def save(self, commit=True):
        # Ensure name and email are saved along with the feedback
        self.instance.name = self.instance.name or self.initial.get('name')
        self.instance.email = self.instance.email or self.initial.get('email')
        return super().save(commit)
