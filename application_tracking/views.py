from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import HttpRequest, HttpResponseForbidden, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.db.models import Q
from django.db import IntegrityError
import csv
from accounts.models import User, UserType
from django.contrib.admin.views.decorators import staff_member_required

from accounts.models import User
from application_tracking.enums import ApplicationStatus
from common.tasks import send_email

from .forms import JobAdvertForm, JobApplicationForm
from .models import JobAdvert, JobApplication


@staff_member_required
def create_advert(request: HttpRequest):
    if not request.user.is_staff:
        messages.error(request, "Vous n'avez pas les permissions nécessaires pour créer une offre.")
        return redirect('home')

    form = JobAdvertForm(request.POST or None)

    if request.method == 'POST':
        if form.is_valid():
            instance: JobAdvert = form.save(commit=False)
            instance.created_by = request.user
            instance.save()
            messages.success(request, "L'offre a été créée avec succès.")
            return redirect(instance.get_absolute_url())
        else:
            messages.error(request, "Veuillez corriger les erreurs dans le formulaire.")
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"{field}: {error}")

    context = {
        "job_advert_form": form,
        "title": "Créer une nouvelle offre",
        "btn_text": "Create advert"
    }

    return render(request, "create_advert.html", context)
  

def list_adverts(request: HttpRequest):
    # Récupérer toutes les offres publiées
    active_jobs = JobAdvert.objects.filter(is_published=True)

    paginator = Paginator(active_jobs, 6)
    requested_page = request.GET.get("page")
    paginated_adverts = paginator.get_page(requested_page)
   
    context = {
        "job_adverts": paginated_adverts,
        "show_header_content": True,
    }
    return render(request, "home.html", context)



def get_advert(request: HttpRequest, advert_id):
    form = JobApplicationForm()
    job_advert = get_object_or_404(JobAdvert, pk=advert_id)
    is_favorite = False
    if request.user.is_authenticated and request.user.user_type == UserType.CANDIDATE:
        is_favorite = job_advert.favorited_by.filter(id=request.user.id).exists()
    
    context = {
        "job_advert": job_advert,
        "application_form": form,
        "is_favorite": is_favorite
    }
    return render(request, "advert.html", context)

@login_required
def toggle_favorite(request: HttpRequest, advert_id):
    if request.user.user_type != UserType.CANDIDATE:
        messages.error(request, "Seuls les candidats peuvent ajouter des offres aux favoris")
        return redirect("job_advert", advert_id=advert_id)

    job_advert = get_object_or_404(JobAdvert, pk=advert_id)
    if job_advert.favorited_by.filter(id=request.user.id).exists():
        job_advert.favorited_by.remove(request.user)
        messages.success(request, "Offre retirée des favoris")
    else:
        job_advert.favorited_by.add(request.user)
        messages.success(request, "Offre ajoutée aux favoris")
    
    return redirect("job_advert", advert_id=advert_id)

@login_required
def my_favorites(request: HttpRequest):
    if request.user.user_type != UserType.CANDIDATE:
        messages.error(request, "Seuls les candidats peuvent accéder aux favoris")
        return redirect("home")

    favorite_jobs = request.user.favorite_jobs.all()
    paginator = Paginator(favorite_jobs, 6)
    requested_page = request.GET.get("page")
    paginated_jobs = paginator.get_page(requested_page)

    context = {
        "favorite_jobs": paginated_jobs
    }
    return render(request, "my_favorites.html", context)

@staff_member_required
def export_visitors_csv(request):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="visitors.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['Email', 'Date d\'inscription', 'Dernière connexion', 'Type d\'utilisateur'])
    
    users = User.objects.all()
    for user in users:
        writer.writerow([user.email, user.created_at, user.last_login, user.user_type])
    
    return response
    
@staff_member_required
def update_advert(request: HttpRequest, advert_id):
    if not request.user.is_staff:
        messages.error(request, "Vous n'avez pas les permissions nécessaires pour modifier une offre.")
        return redirect('home')

    advert: JobAdvert = get_object_or_404(JobAdvert, pk=advert_id)
    
    if request.user != advert.created_by and not request.user.is_superuser:
        messages.error(request, "Vous n'êtes pas autorisé à modifier cette offre.")
        return redirect('home')
    
    form = JobAdvertForm(request.POST or None, instance=advert)
    if request.method == 'POST':
        if form.is_valid():
            instance: JobAdvert = form.save(commit=False)
            instance.save()
            messages.success(request, "L'offre a été mise à jour avec succès.")
            return redirect(instance.get_absolute_url())
        else:
            messages.error(request, "Veuillez corriger les erreurs dans le formulaire.")
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"{field}: {error}")
    
    context = {
        "job_advert_form": form,
        "btn_text": "Update advert"
    }
    return render(request, "create_advert.html", context)
    

@staff_member_required
def delete_advert(request: HttpRequest, advert_id):
    advert: JobAdvert = get_object_or_404(JobAdvert, pk=advert_id)
    
    advert.delete()
    messages.success(request, "Advert deleted successfully.")
    return redirect("my_jobs")
 


@login_required
def apply(request: HttpRequest, advert_id):
    advert = get_object_or_404(JobAdvert, pk=advert_id)
    if request.user.user_type != UserType.CANDIDATE:
        messages.error(request, "Seuls les candidats peuvent postuler aux offres")
        return redirect("job_advert", advert_id=advert_id)

    if request.method == "POST":
        form = JobApplicationForm(request.POST, request.FILES)
        if form.is_valid():
            # Vérifier si l'utilisateur a déjà postulé à cette offre
            if advert.applications.filter(user=request.user).exists():
                messages.error(request, "Vous avez déjà postulé pour cette offre. Un candidat ne peut postuler qu'une seule fois à chaque offre.")
                return redirect("job_advert", advert_id=advert_id)
            
            # Save the new application
            application: JobApplication = form.save(commit=False)
            application.job_advert = advert
            application.user = request.user
            try:
                application.save()
                messages.success(request, "Votre candidature a été soumise avec succès.")
            except IntegrityError:
                messages.error(request, "Vous avez déjà postulé pour cette offre. Un candidat ne peut postuler qu'une seule fois à chaque offre.")
            return redirect("job_advert", advert_id=advert_id)
            messages.success(request, "Application submitted successfully.")
            return redirect("job_advert", advert_id=advert_id)

    else:
        form = JobApplicationForm()
    
    context = {
        "job_advert": advert,
        "application_form": form
    }
    return render(request, "advert.html", context)



@login_required
def my_applications(request: HttpRequest):
    if request.user.user_type != UserType.CANDIDATE:
        messages.error(request, "Seuls les candidats peuvent accéder à leurs candidatures")
        return redirect("home")
    
    applications = JobApplication.objects.filter(user=request.user).order_by('-created_at')
    
    context = {
        "applications": applications
    }
    
    return render(request, "my_applications.html", context)


@login_required
def edit_application(request: HttpRequest, application_id):
    application = get_object_or_404(JobApplication, pk=application_id, user=request.user)
    
    # Vérifier si la candidature peut être modifiée (statut APPLIED uniquement)
    if application.status != ApplicationStatus.APPLIED:
        messages.error(request, "Cette candidature ne peut plus être modifiée car elle a déjà été examinée.")
        return redirect("my_applications")
    
    if request.method == "POST":
        form = JobApplicationForm(request.POST, request.FILES, instance=application)
        if form.is_valid():
            form.save()
            messages.success(request, "Votre candidature a été mise à jour avec succès.")
            return redirect("my_applications")
    else:
        form = JobApplicationForm(instance=application)
    
    context = {
        "form": form,
        "application": application
    }
    
    return render(request, "edit_application.html", context)


@staff_member_required
def my_jobs(request: HttpRequest):
    user: User = request.user
    jobs = JobAdvert.objects.filter(created_by=user)
    paginator = Paginator(jobs, 3)
    requested_page = request.GET.get("page")
    paginated_jobs = paginator.get_page(requested_page)

    context = {
        "my_jobs": paginated_jobs,
        "current_date": timezone.now().date()
    }

    return render(request, "my_jobs.html",  context)


@staff_member_required
def advert_applications(request: HttpRequest, advert_id):
    advert: JobAdvert = get_object_or_404(JobAdvert, pk=advert_id)
    
    applications = advert.applications.all()
    paginator = Paginator(applications, 6)
    requested_page = request.GET.get("page")
    paginated_applications = paginator.get_page(requested_page)

    context = {
        "applications": paginated_applications,
        "advert":advert
    }
    return render(request, "advert_applications.html", context)
    
@staff_member_required
def decide(request: HttpRequest, job_application_id):
    job_application: JobApplication = get_object_or_404(JobApplication, pk=job_application_id)
    
    if request.method == "POST":
        status = request.POST.get("status")
        job_application.status = status
        job_application.save(update_fields=["status"])
        messages.success(request, f"Application status updated to {status}")

        if status == ApplicationStatus.REJECTED:
            context = {
                "applicant_name":job_application.name,
                "job_title":job_application.job_advert.title,
                "company_name":job_application.job_advert.company_name,
            }
            send_email.delay(
                f"Application Outcome for {job_application.job_advert.title}",
                [job_application.email],
                "emails/job_application_update.html",
                context
            )
        
        return redirect("advert_applications", advert_id=job_application.job_advert.id)


def search(request: HttpRequest):
    keyword = request.GET.get("keyword")
    location = request.GET.get("location")
    result = JobAdvert.objects.search(keyword, location)
    paginator = Paginator(result, 6)
    requested_page = request.GET.get("page")
    paginated_adverts = paginator.get_page(requested_page)

    context = {
        "job_adverts": paginated_adverts
    }
    return render(request, "home.html", context)


@staff_member_required
def admin_my_jobs(request: HttpRequest):
    user: User = request.user
    jobs = JobAdvert.objects.filter(created_by=user)
    paginator = Paginator(jobs, 6)
    requested_page = request.GET.get("page")
    paginated_jobs = paginator.get_page(requested_page)

    context = {
        "my_jobs": paginated_jobs,
        "current_date": timezone.now().date()
    }

    return render(request, "admin/my_jobs_dashboard.html", context)


@login_required
def view_application(request, pk):
    application = get_object_or_404(JobApplication, pk=pk)
    # Seul le candidat concerné ou un staff peut voir la candidature
    if request.user != application.user and not request.user.is_staff:
        return HttpResponseForbidden("Vous n'avez pas le droit de voir cette candidature.")
    return render(request, 'application_detail.html', {'application': application})


