from django import forms
from .models import Incident, Comment
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

class IncidentForm(forms.ModelForm):
    class Meta:
        model = Incident
        fields = ['title', 'description', 'category']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Incident title'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Detailed description'}),
            'category': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Category'}),
        }

class EditIncidentForm(forms.ModelForm):
    class Meta:
        model = Incident
        fields = ['title', 'description', 'category', 'priority']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'category': forms.TextInput(attrs={'class': 'form-control'}),
            'priority': forms.Select(attrs={'class': 'form-select'}),
        }

class IncidentStatusForm(forms.ModelForm):
    class Meta:
        model = Incident
        fields = ['status', 'resolution_notes', 'assigned_to']
        widgets = {
            'status': forms.Select(attrs={'class': 'form-select'}),
            'resolution_notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Resolution details...'}),
            'assigned_to': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Only show staff members in the assigned_to dropdown
        self.fields['assigned_to'].queryset = User.objects.filter(is_staff=True)
        # Make assigned_to required when assigning
        self.fields['assigned_to'].required = True


class AssignIncidentForm(forms.ModelForm):
    class Meta:
        model = Incident
        fields = ['assigned_to', 'resolution_notes']
        widgets = {
            'assigned_to': forms.Select(attrs={'class': 'form-select'}),
            'resolution_notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Initial notes...'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Only show staff members in the assigned_to dropdown
        self.fields['assigned_to'].queryset = User.objects.filter(is_staff=True)
        # Make assigned_to required
        self.fields['assigned_to'].required = True
        # Make resolution_notes optional
        self.fields['resolution_notes'].required = False
        self.fields['assigned_to'].required = False

class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ['text']
        widgets = {
            'text': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Add a comment or update...'
            }),
        }

class OTPForm(forms.Form):
    code = forms.CharField(
        max_length=6,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter the 6-digit OTP',
            'autocomplete': 'one-time-code',
        }),
        label='OTP Code'
    )


class IncidentFilterForm(forms.Form):
    PRIORITY_FILTER = [('', 'All Priorities')] + list(Incident.PRIORITY_CHOICES)
    STATUS_FILTER = [('', 'All Statuses')] + list(Incident.STATUS_CHOICES)

    priority = forms.ChoiceField(
        choices=PRIORITY_FILTER,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    status = forms.ChoiceField(
        choices=STATUS_FILTER,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    search = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Search by title or description...'
        })
    )
    assigned_to_me = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        label='Only show incidents assigned to me'
    )

class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)        

    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'password1': forms.PasswordInput(attrs={'class': 'form-control'}),
            'password2': forms.PasswordInput(attrs={'class': 'form-control'}),
        }