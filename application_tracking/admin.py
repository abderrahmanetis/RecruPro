from django.contrib import admin
from django.shortcuts import render
from .models import JobAdvert, JobApplication, MyJobs
from django.utils.html import format_html
from django.urls import reverse
from django.http import HttpResponse
import csv
from io import StringIO
from django.utils import timezone
from django.db import models

def export_to_csv(modeladmin, request, queryset):
    buffer = StringIO()
    writer = csv.writer(buffer)
    
    # Écrire l'en-tête selon le modèle
    if modeladmin.model == JobAdvert:
        writer.writerow(['Titre', 'Nom de l\'entreprise', 'Type de contrat', 'Type de poste', 'Date limite', 'Créé par', 'Créé le'])
        for obj in queryset:
            writer.writerow([
                obj.title,
                obj.company_name,
                obj.employment_type,
                obj.job_type,
                obj.deadline,
                obj.created_by.email if obj.created_by else '',
                obj.created_at
            ])
    elif modeladmin.model == JobApplication:
        writer.writerow(['Nom', 'Email', 'Offre d\'emploi', 'Statut', 'Créé le'])
        for obj in queryset:
            writer.writerow([
                obj.name,
                obj.email,
                obj.job_advert.title,
                obj.status,
                obj.created_at
            ])
    
    buffer.seek(0)
    response = HttpResponse(buffer.getvalue(), content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="{modeladmin.model.__name__.lower()}s.csv"'
    return response

export_to_csv.short_description = "Exporter en CSV"

@admin.register(JobAdvert)
class JobAdvertAdmin(admin.ModelAdmin):
    list_display = ('title', 'company_name', 'employment_type', 'job_type', 'deadline', 'created_by', 'created_at')
    list_filter = ('employment_type', 'job_type', 'deadline')
    search_fields = ('title', 'company_name', 'description', 'skills')
    date_hierarchy = 'created_at'
    actions = [export_to_csv]

    def get_urls(self):
        from django.urls import path
        urls = super().get_urls()
        custom_urls = [
            path('dashboard/', self.admin_site.admin_view(self.dashboard_view), name='my_jobs_dashboard'),
        ]
        return custom_urls + urls

    def dashboard_view(self, request):
        # Données pour le tableau des surfaces
        job_titles = JobAdvert.objects.values_list('title', flat=True)
        job_locations = JobAdvert.objects.values_list('location', flat=True)

        context = {
            'job_titles': list(job_titles),
            'job_locations': list(job_locations),
        }

        return render(request, 'admin/dashboard.html', context)

@admin.register(JobApplication)
class JobApplicationAdmin(admin.ModelAdmin):
    list_display = ('name', 'email', 'job_advert', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('name', 'email')
    date_hierarchy = 'created_at'
    actions = [export_to_csv]

    def get_urls(self):
        from django.urls import path
        urls = super().get_urls()
        custom_urls = [
            path('dashboard/', self.admin_site.admin_view(self.dashboard_view), name='job_application_dashboard'),
        ]
        return custom_urls + urls

    def dashboard_view(self, request):
        # Vérifiez les valeurs des statistiques
        new_applications = JobApplication.objects.filter(status='new').count()
        in_progress_applications = JobApplication.objects.filter(status='in_progress').count()
        accepted_applications = JobApplication.objects.filter(status='accepted').count()
        rejected_applications = JobApplication.objects.filter(status='rejected').count()
        applied_count = JobApplication.objects.filter(status='APPLIED').count()
        rejected_count = JobApplication.objects.filter(status='REJECTED').count()
        interview_count = JobApplication.objects.filter(status='INTERVIEW').count()

        context = {
            'new_applications': new_applications or 0,
            'in_progress_applications': in_progress_applications or 0,
            'accepted_applications': accepted_applications or 0,
            'rejected_applications': rejected_applications or 0,
            'applied_count': applied_count,
            'rejected_count': rejected_count,
            'interview_count': interview_count,
        }

        return render(request, 'admin/dashboard.html', context)

@admin.register(MyJobs)
class MyJobsAdmin(admin.ModelAdmin):
    # icon_name = 'fas fa-briefcase'
    list_display = (
        'title', 'company_name', 'created_at', 'deadline', 'status_display', 'total_applicants', 'actions_column'
    )
    search_fields = ('title', 'company_name')
    list_filter = ('deadline',)
    date_hierarchy = 'created_at'

    def status_display(self, obj):
        if obj.deadline and obj.deadline >= obj.created_at.date():
            return format_html('<span style="color: white; background: #218838; border-radius: 5px; padding: 2px 8px;">Ouvert</span>')
        else:
            return format_html('<span style="color: white; background: #dc3545; border-radius: 5px; padding: 2px 8px;">Fermé</span>')
    status_display.short_description = 'Statut'

    def total_applicants(self, obj):
        return obj.applications.count()
    total_applicants.short_description = 'Total'

    def actions_column(self, obj):
        view_url = reverse('admin:application_tracking_jobapplication_changelist') + f'?job_advert__id__exact={obj.id}'
        details_url = reverse('admin:application_tracking_jobadvert_change', args=[obj.id])
        edit_url = reverse('admin:application_tracking_jobadvert_change', args=[obj.id])
        delete_url = reverse('admin:application_tracking_jobadvert_delete', args=[obj.id])
        return format_html(
            f'<a class="button" style="margin-right:2px;background:#007bff;color:white;padding:2px 8px;border-radius:4px;" href="{view_url}">Voir</a>'
            f'<a class="button" style="margin-right:2px;background:#28a745;color:white;padding:2px 8px;border-radius:4px;" href="{details_url}">Détails</a>'
            f'<a class="button" style="margin-right:2px;background:#ffc107;color:black;padding:2px 8px;border-radius:4px;" href="{edit_url}">Modifier</a>'
            f'<a class="button" style="background:#dc3545;color:white;padding:2px 8px;border-radius:4px;" href="{delete_url}">Supprimer</a>'
        )
    actions_column.short_description = 'Actions'

    def get_urls(self):
        from django.urls import path
        urls = super().get_urls()
        custom_urls = [
            path('dashboard/', self.admin_site.admin_view(self.dashboard_view), name='my_jobs_dashboard'),
        ]
        return custom_urls + urls

    def dashboard_view(self, request):
        # Utilisez un champ existant comme `is_published`
        active_jobs = JobAdvert.objects.filter(is_published=True).count()
        expired_jobs = JobAdvert.objects.filter(deadline__lt=timezone.now()).count()
        pending_jobs = JobAdvert.objects.filter(is_published=False).count()

        context = {
            'active_jobs': active_jobs,
            'expired_jobs': expired_jobs,
            'pending_jobs': pending_jobs,
        }

        return render(request, 'admin/dashboard.html', context)