from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import WorkerProfile, EmployerProfile, SkillVerification, Job

class WorkerRegistrationForm(UserCreationForm):
    """Registration form for workers"""
    first_name = forms.CharField(max_length=100, required=True)
    last_name = forms.CharField(max_length=100, required=True)
    phone_number = forms.CharField(max_length=20, required=True)
    country = forms.CharField(max_length=100, required=True)
    city = forms.CharField(max_length=100, required=True)
    primary_skill = forms.CharField(max_length=200, required=True)
    years_experience = forms.IntegerField(min_value=0, required=True)
    
    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email', 'password1', 'password2']
    
    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        if commit:
            user.save()
            WorkerProfile.objects.create(
                user=user,
                phone_number=self.cleaned_data['phone_number'],
                country=self.cleaned_data['country'],
                city=self.cleaned_data['city'],
                primary_skill=self.cleaned_data['primary_skill'],
                years_experience=self.cleaned_data['years_experience']
            )
        return user

class EmployerRegistrationForm(UserCreationForm):
    """Registration form for employers"""
    first_name = forms.CharField(max_length=100, required=True)
    last_name = forms.CharField(max_length=100, required=True)
    company_name = forms.CharField(max_length=200, required=True)
    phone_number = forms.CharField(max_length=20, required=True)
    country = forms.CharField(max_length=100, required=True)
    city = forms.CharField(max_length=100, required=True)
    
    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email', 'password1', 'password2']
    
    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        if commit:
            user.save()
            EmployerProfile.objects.create(
                user=user,
                company_name=self.cleaned_data['company_name'],
                phone_number=self.cleaned_data['phone_number'],
                country=self.cleaned_data['country'],
                city=self.cleaned_data['city']
            )
        return user

class SkillVerificationForm(forms.ModelForm):
    """Form for workers to submit skill verification"""
    class Meta:
        model = SkillVerification
        fields = ['skill_name', 'video', 'photos', 'description']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
            'photos': forms.HiddenInput(),  # Handled by JS
        }

class JobForm(forms.ModelForm):
    """Form for employers to post jobs"""
    required_skills = forms.CharField(
        widget=forms.TextInput(attrs={'placeholder': 'e.g., Housekeeping, Plumbing, Cooking'}),
        help_text="Comma-separated skills"
    )
    
    class Meta:
        model = Job
        fields = ['title', 'description', 'required_skills', 'location', 'budget_min', 'budget_max', 'is_negotiable', 'duration_days', 'spots_available']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 5}),
        }
    
    def clean_required_skills(self):
        skills = self.cleaned_data['required_skills']
        return [s.strip() for s in skills.split(',') if s.strip()]