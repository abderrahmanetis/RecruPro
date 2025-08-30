import pytest
from django.contrib.messages import get_messages
from django.test.client import Client
from django.urls import reverse

from accounts.tests.factories import UserFactory
from application_tracking.models import JobAdvert, JobApplication
from django.core.files.uploadedfile import SimpleUploadedFile

from .factories import JobAdvertFactory, JobApplicationFactory, fake
from application_tracking.enums import ApplicationStatus

pytestmark = pytest.mark.django_db

def test_liste_offres(client: Client, user_instance):
    JobAdvertFactory.create_batch(20, created_by=user_instance, deadline=fake.future_date())
    JobAdvertFactory.create_batch(5, created_by=user_instance, deadline=fake.past_date())
    url = reverse("home")
    response = client.get(url)
    assert response.status_code == 200
    assert "job_adverts" in response.context

    offres_paginees = response.context["job_adverts"]
    assert offres_paginees.paginator.count == 20
    assert len(offres_paginees.object_list) == 10


def test_consulter_une_offre(client: Client, user_instance):
    offre = JobAdvertFactory(created_by=user_instance)
    url = reverse("job_advert", kwargs={"advert_id": offre.id})
    response = client.get(url)
    assert response.status_code == 200
    assert "job_advert" in response.context
    assert "application_form" in response.context


def test_creer_offre(authenticate_user_client):
    client, user = authenticate_user_client
    # Rendre l'utilisateur administrateur pour les tests
    user.is_staff = True
    user.save()
    url = reverse("create_advert")

    donnees_requete = {
        "title": "Titre",
        "company_name": "Ridwanray Inc",
        "employment_type": "CDD",
        "experience_level": "Senior",
        "job_type": "Télétravail",
        "deadline": "2025-02-01",
        "skills": "Python, Django",
        "description": "Exemple"
    }

    response = client.post(url, donnees_requete)
    assert response.status_code == 302

    assert JobAdvert.objects.count() == 1
    assert JobAdvert.objects.filter(created_by=user).count() == 1

    messages = list(get_messages(response.wsgi_request))
    assert len(messages) == 1
    assert messages[0].level_tag == "success"


def test_supprimer_offre(authenticate_user_client):
    client, user = authenticate_user_client
    # Rendre l'utilisateur administrateur pour les tests
    user.is_staff = True
    user.save()
    offre = JobAdvertFactory(created_by=user)
    url = reverse("delete_advert", kwargs={"advert_id":offre.id})
    response = client.post(url)
    assert response.status_code == 302
    assert response.url == reverse("my_jobs")

    messages = list(get_messages(response.wsgi_request))
    assert len(messages) == 1
    assert messages[0].level_tag == "success"
    assert JobAdvert.objects.count() == 0


def test_modifier_offre(authenticate_user_client):
    client, user = authenticate_user_client
    # Rendre l'utilisateur administrateur pour les tests
    user.is_staff = True
    user.save()
    offre: JobAdvert = JobAdvertFactory(created_by=user, title="RR", company_name="YY")
    url = reverse("update_advert", kwargs={"advert_id": offre.id})

    donnees_requete = {
        "title": "Mis à jour",
        "company_name": "Ridwanray",
        "employment_type": "CDD",
        "experience_level": "Senior",
        "job_type": "Télétravail",
        "deadline": "2025-02-01",
        "skills": "Python, Django",
        "description": "Exemple"
    }

    response = client.post(url, donnees_requete)
    assert response.status_code == 302
    assert response.url == reverse("job_advert", kwargs={"advert_id":offre.id})

    messages = list(get_messages(response.wsgi_request))
    assert len(messages) == 1
    assert messages[0].level_tag == "success"

    offre.refresh_from_db()
    assert offre.title == donnees_requete["title"]
    assert offre.company_name == donnees_requete["company_name"]


# Le test pour mes_candidatures a été supprimé car la fonctionnalité a été retirée


def test_obtenir_mes_offres(authenticate_user_client):
    client, user = authenticate_user_client
    # Rendre l'utilisateur administrateur pour les tests
    user.is_staff = True
    user.save()
    JobAdvertFactory.create_batch(4, created_by=user)
    JobAdvertFactory.create_batch(2, created_by=UserFactory())
    url = reverse("my_jobs")
    response = client.get(url)

    assert response.status_code == 200
    assert "my_jobs" in response.context
    assert len(response.context["my_jobs"].object_list) == 4


def test_postuler_a_une_offre(client, user_instance):
    offre = JobAdvertFactory(created_by=user_instance)
    url = reverse("apply_for_job", kwargs={"advert_id": offre.id})

    cv = SimpleUploadedFile("exemple.pdf", b"contenu")

    donnees_requete = {
        "name": "Nom aléatoire",
        "email": "aleatoire@gmail.com",
        "portfolio_url": "https://docs.djangoproject.com/fr/",
        "cv": cv
    }
    response = client.post(url, donnees_requete)
    assert response.status_code == 302
    assert response.url == reverse("job_advert", kwargs={"advert_id":offre.id})

    messages = list(get_messages(response.wsgi_request))
    assert len(messages) == 1
    assert messages[0].level_tag == "success"

    candidature = JobApplication.objects.filter(email=donnees_requete["email"]).first()
    assert candidature.name == donnees_requete["name"]
    assert candidature.cv.name.endswith(".pdf")

    candidature.cv.delete(save=False)


def test_postuler_avec_email_duplique(client: Client, user_instance):
    offre = JobAdvertFactory(created_by=user_instance)
    candidature = JobApplicationFactory(job_advert=offre, email="abcabc1@gmail.com")

    url = reverse("apply_for_job", kwargs={"advert_id": offre.id})

    cv = SimpleUploadedFile("exemple.pdf", b"contenu")

    donnees_requete = {
        "name": "Nom aléatoire",
        "email": candidature.email,
        "portfolio_url": "https://docs.djangoproject.com/fr/",
        "cv": cv
    }
    response = client.post(url, donnees_requete)
    assert response.status_code == 302
    assert response.url == reverse("job_advert", kwargs={"advert_id":offre.id})

    messages = list(get_messages(response.wsgi_request))
    assert len(messages) == 1
    assert messages[0].level_tag == "error"

    assert JobApplication.objects.filter(email=candidature.email, job_advert=offre.id).count() == 1


def test_decider_candidature_autorise(authenticate_user_client):
    client, user = authenticate_user_client
    # Rendre l'utilisateur administrateur pour les tests
    user.is_staff = True
    user.save()
    offre = JobAdvertFactory(created_by=user)
    candidature = JobApplicationFactory(job_advert=offre, email="aleatoire@gmail.com",
                                     status=ApplicationStatus.APPLIED)
    url = reverse("decide", kwargs={"job_application_id": candidature.id})
    donnees_requete = {
        "status": "INTERVIEW"
    }
    response = client.post(url, donnees_requete)
    assert response.status_code == 302
    assert response.url == reverse("advert_applications", kwargs={"advert_id":offre.id})

    candidature.refresh_from_db()
    assert candidature.status == donnees_requete["status"]


def test_decider_candidature_non_autorise(authenticate_user_client):
    client, _ = authenticate_user_client
    offre = JobAdvertFactory(created_by=UserFactory())
    candidature = JobApplicationFactory(job_advert=offre, email="aleatoire@gmail.com",
                                     status=ApplicationStatus.APPLIED)
    url = reverse("decide", kwargs={"job_application_id": candidature.id})
    donnees_requete = {
        "status": "INTERVIEW"
    }
    response = client.post(url, donnees_requete)
    assert response.status_code == 403
    candidature.refresh_from_db()
    assert candidature.status == "APPLIED"


def test_obtenir_candidats_pour_une_offre(authenticate_user_client):
    client, user = authenticate_user_client
    # Rendre l'utilisateur administrateur pour les tests
    user.is_staff = True
    user.save()
    offre1 = JobAdvertFactory(created_by=user)
    JobApplicationFactory.create_batch(5, job_advert=offre1, email="abcabc4@gmail.com")

    offre2 = JobAdvertFactory(created_by=user)
    JobApplicationFactory.create_batch(2, job_advert=offre2, email="abcabc4@gmail545.com")

    url = reverse("advert_applications", kwargs={"advert_id":offre2.id})

    response = client.get(url)
    assert response.status_code == 200
    assert "applications" in response.context
    assert len(response.context["applications"].object_list) == 2


def test_recherche():
    # TODO: À implémenter
    ...


def test_non_admin_ne_peut_pas_acceder_gestion_offres(authenticate_user_client):
    """Test que les utilisateurs non-administrateurs ne peuvent pas accéder aux fonctionnalités de gestion des offres"""
    client, user = authenticate_user_client
    # S'assurer que l'utilisateur n'est pas administrateur
    user.is_staff = False
    user.save()
    
    # Tester l'accès à create_advert
    url = reverse("create_advert")
    response = client.get(url)
    assert response.status_code == 302  # Redirection vers la page de login admin
    
    # Tester l'accès à my_jobs
    url = reverse("my_jobs")
    response = client.get(url)
    assert response.status_code == 302  # Redirection vers la page de login admin
    
    # Créer une offre pour tester les autres fonctionnalités
    offre = JobAdvertFactory(created_by=user)
    
    # Tester l'accès à update_advert
    url = reverse("update_advert", kwargs={"advert_id": offre.id})
    response = client.get(url)
    assert response.status_code == 302  # Redirection vers la page de login admin
    
    # Tester l'accès à delete_advert
    url = reverse("delete_advert", kwargs={"advert_id": offre.id})
    response = client.post(url)
    assert response.status_code == 302  # Redirection vers la page de login admin
    assert JobAdvert.objects.count() == 1  # L'offre n'a pas été supprimée
    
    # Créer une candidature pour tester l'accès aux fonctionnalités de gestion des candidatures
    candidature = JobApplicationFactory(job_advert=offre, email="test@example.com",
                                    status=ApplicationStatus.APPLIED)
    
    # Tester l'accès à advert_applications
    url = reverse("advert_applications", kwargs={"advert_id": offre.id})
    response = client.get(url)
    assert response.status_code == 302  # Redirection vers la page de login admin
    
    # Tester l'accès à decide
    url = reverse("decide", kwargs={"job_application_id": candidature.id})
    donnees_requete = {"status": "INTERVIEW"}
    response = client.post(url, donnees_requete)
    assert response.status_code == 302  # Redirection vers la page de login admin
    
    # Vérifier que le statut n'a pas été modifié
    candidature.refresh_from_db()
    assert candidature.status == ApplicationStatus.APPLIED