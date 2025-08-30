from django.urls import path
from . import views

urlpatterns = [
    path("", views.list_adverts, name="home"),
    path("search/", views.search, name="search"),
    path("create/", views.create_advert, name="create_advert"),
    path("my-applications/", views.my_applications, name="my_applications"),
    path("application/<uuid:application_id>/edit/", views.edit_application, name="edit_application"),
    path("my-jobs/", views.my_jobs, name="my_jobs"),
    path("<uuid:advert_id>/", views.get_advert, name="job_advert"),
    path("<uuid:advert_id>/apply/", views.apply, name="apply_for_job"),
    path("<uuid:advert_id>/applications/", views.advert_applications, name="advert_applications"),
    path("<uuid:job_application_id>/decide/", views.decide, name="decide"),
    path("<uuid:advert_id>/update/", views.update_advert, name="update_advert"),
    path("<uuid:advert_id>/delete/", views.delete_advert, name="delete_advert"),
    path("application/<uuid:pk>/", views.view_application, name="view_application"),
]