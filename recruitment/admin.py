from django.contrib import admin
from django.urls import path
from django.shortcuts import render
from django.db.models import Count, Q
from .models import JobAdvert, JobApplication, MyJobs

@admin.register(JobAdvert)
class JobAdvertAdmin(admin.ModelAdmin):
    list_display = ('title', 'company', 'location', 'job_type', 'status', 'created_at')
    list_filter = ('status', 'job_type', 'created_at')
    search_fields = ('title', 'company', 'location')
    date_hierarchy = 'created_at'
    actions = ['export_as_csv']

    def export_as_csv(self, request, queryset):
        import csv
        from django.http import HttpResponse
        import io

        f = io.StringIO()
        writer = csv.writer(f)
        writer.writerow(['Title', 'Company', 'Location', 'Job Type', 'Status', 'Created At'])
        for obj in queryset:
            writer.writerow([obj.title, obj.company, obj.location, obj.job_type, obj.status, obj.created_at])
        
        f.seek(0)
        response = HttpResponse(f, content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename=job_adverts.csv'
        return response
    export_as_csv.short_description = "Export selected as CSV"

@admin.register(JobApplication)
class JobApplicationAdmin(admin.ModelAdmin):
    list_display = ('job', 'candidate', 'status', 'applied_at')
    list_filter = ('status', 'applied_at')
    search_fields = ('job__title', 'candidate__username')
    date_hierarchy = 'applied_at'
    actions = ['export_as_csv']

    def export_as_csv(self, request, queryset):
        import csv
        from django.http import HttpResponse
        import io

        f = io.StringIO()
        writer = csv.writer(f)
        writer.writerow(['Job', 'Candidate', 'Status', 'Applied At'])
        for obj in queryset:
            writer.writerow([obj.job.title, obj.candidate.username, obj.status, obj.applied_at])
        
        f.seek(0)
        response = HttpResponse(f, content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename=job_applications.csv'
        return response
    export_as_csv.short_description = "Export selected as CSV"

@admin.register(MyJobs)
class MyJobsAdmin(admin.ModelAdmin):
    list_display = ('title', 'company', 'location', 'job_type', 'status', 'created_at')
    list_filter = ('status', 'job_type', 'created_at')
    search_fields = ('title', 'company', 'location')
    date_hierarchy = 'created_at'

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path('dashboard/', self.admin_site.admin_view(self.dashboard_view), name='recruitment-dashboard'),
        ]
        return custom_urls + urls

    def dashboard_view(self, request):
        # Statistiques des offres d'emploi
        active_jobs = JobAdvert.objects.filter(status='active').count()
        expired_jobs = JobAdvert.objects.filter(status='expired').count()
        pending_jobs = JobAdvert.objects.filter(status='pending').count()

        # Statistiques des candidatures
        new_applications = JobApplication.objects.filter(status='new').count()
        in_progress_applications = JobApplication.objects.filter(status='in_progress').count()
        accepted_applications = JobApplication.objects.filter(status='accepted').count()
        rejected_applications = JobApplication.objects.filter(status='rejected').count()

        context = {
            'active_jobs': active_jobs,
            'expired_jobs': expired_jobs,
            'pending_jobs': pending_jobs,
            'new_applications': new_applications,
            'in_progress_applications': in_progress_applications,
            'accepted_applications': accepted_applications,
            'rejected_applications': rejected_applications,
        }

        return render(request, 'admin/dashboard.html', context) 