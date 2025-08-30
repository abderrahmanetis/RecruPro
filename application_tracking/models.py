from django.db import models
from django.urls import reverse
from django.utils import timezone
from django.db.models import Q

from accounts.models import User
from common.models import BaseModel

from .enums import (ApplicationStatus, EmploymentType, ExperienceLevel,
                    LocationTypeChoice)


class JobAdvertQuerySet(models.QuerySet):

    def active(self):
        return self.filter(is_published=True, deadline__gte=timezone.now().date())


    def search(self, keyword, location):

        query = Q()

        if keyword:
            query &= (
                Q(title__icontains=keyword)
                | Q(company_name__icontains=keyword)
                | Q(description__icontains=keyword)
                | Q(skills__icontains=keyword)
            )

        if location:
            query &= Q(location__icontains=location)

        return self.active().filter(query)


class JobAdvert(BaseModel):
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('expired', 'Expired'),
        ('pending', 'Pending'),
    ]
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    title = models.CharField(max_length=150, verbose_name="Titre")
    company_name = models.CharField(max_length=150, verbose_name="Nom de l'entreprise")
    employment_type = models.CharField(max_length=50, choices=EmploymentType, verbose_name="Type de contrat")
    experience_level = models.CharField(max_length=50, choices=ExperienceLevel, verbose_name="Niveau d'expérience")
    description = models.TextField(verbose_name="Description")
    job_type = models.CharField(max_length=50, choices=LocationTypeChoice, verbose_name="Type de poste")
    location = models.CharField(max_length=255, null=True, blank=True, verbose_name="Localisation")
    is_published = models.BooleanField(default=True, verbose_name="Est publié")
    deadline = models.DateField(verbose_name="Date limite")
    skills = models.CharField(max_length=255, verbose_name="Compétences")
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="Créé par")
    favorited_by = models.ManyToManyField(User, related_name='favorite_jobs', blank=True, verbose_name="Favorisé par")

    objects = JobAdvertQuerySet.as_manager()

    class Meta:
        ordering = ("-created_at",)
        verbose_name = "Offre d'emploi"
        verbose_name_plural = "Offres d'emploi"

    
    def publish_advert(self) -> None:
        self.is_published = True
        self.save(update_fields=["is_published"])

    @property
    def total_applicants(self):
        return self.applications.count()
    
    def get_absolute_url(self):
        return reverse("job_advert", kwargs={"advert_id": self.id})
    

class JobApplication(BaseModel):
    name = models.CharField(max_length=50, verbose_name="Nom")
    email = models.EmailField(verbose_name="Email")
    portfolio_url = models.URLField(verbose_name="URL du portfolio")
    cv = models.FileField(verbose_name="CV")
    status = models.CharField(max_length=20, choices=ApplicationStatus.choices, 
                              default=ApplicationStatus.APPLIED, verbose_name="Statut")
    job_advert = models.ForeignKey(JobAdvert, related_name="applications", on_delete=models.CASCADE, verbose_name="Offre d'emploi")
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, verbose_name="Utilisateur")

    class Meta:
        verbose_name = "Candidature"
        verbose_name_plural = "Candidatures"
        # Assurer qu'un utilisateur ne peut postuler qu'une seule fois à une offre
        unique_together = ['user', 'job_advert']

    @staticmethod
    def find_duplicate_applications():
        query = """
        SELECT user_id, job_advert_id, COUNT(*) 
        FROM application_tracking_jobapplication 
        GROUP BY user_id, job_advert_id 
        HAVING COUNT(*) > 1;
        """
        return query

    @staticmethod
    def remove_duplicate_applications():
        query = """
        DELETE FROM application_tracking_jobapplication 
        WHERE id NOT IN (
            SELECT MIN(id) 
            FROM application_tracking_jobapplication 
            GROUP BY user_id, job_advert_id
        );
        """
        return query


class MyJobs(JobAdvert):
    class Meta:
        proxy = True
        verbose_name = "Mon offre"
        verbose_name_plural = "Mes offres"

