from django.forms import ModelForm
from .models import JobAdvert, JobApplication
from django import forms



class JobAdvertForm(ModelForm):
    class Meta:
        model = JobAdvert
        fields = [
            "title",
            "company_name", 
            "employment_type",
            "experience_level",
            "job_type",
            "location",
            "description",
            "skills",
            "is_published",
            "deadline"
        ]

        widgets = {
            "title": forms.TextInput(attrs={"placeholder":"Titre du poste", "class":"form-control"}),
            "description": forms.Textarea(attrs={"placeholder":"Description", "class":"form-control"}),
            "company_name": forms.TextInput(attrs={"placeholder":"Nom de l'entreprise", "class":"form-control"}),
            "employment_type": forms.Select(attrs={"class":"form-control"}),
            "experience_level": forms.Select(attrs={"class":"form-control"}),
            "job_type": forms.Select(attrs={"class":"form-control"}),
            "location": forms.TextInput(attrs={"placeholder":"Optionnel", "class":"form-control"}),
            "deadline": forms.DateInput(attrs={"placeholder":"Date", "class":"form-control", "type":"date"}),
            "skills": forms.TextInput(attrs={"placeholder":"Compétences séparées par des virgules", "class":"form-control"}),

        }


from django import forms
from .models import JobApplication

class JobApplicationForm(forms.ModelForm):
    class Meta:
        model = JobApplication
        fields = ['name', 'email', 'portfolio_url', 'cv']
        labels = {
            'name': 'Nom',
            'email': 'E-mail',
            'portfolio_url': 'Lien du portfolio',
            'cv': 'CV',
        }
        widgets = {
            'name': forms.TextInput(attrs={'placeholder': 'Votre nom'}),
            'email': forms.EmailInput(attrs={'placeholder': 'Votre e-mail'}),
           "portfolio_url": forms.URLInput(attrs={"placeholder": "Lien du portfolio", "class":"form-control"}),
        }
 