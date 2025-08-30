INSTALLED_APPS = [
    'jazzmin',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django_extensions',
    'accounts',
    'recruitment',
]

JAZZMIN_SETTINGS = {
    "site_title": "Administration Recrutement",
    "site_header": "Recrutement",
    "site_brand": "Recrutement",
    "site_logo": None,
    "login_logo": None,
    "login_logo_dark": None,
    "site_logo_classes": "img-circle",
    "site_icon": None,
    "welcome_sign": "Bienvenue dans l'administration du Recrutement",
    "copyright": "Recrutement SARL",
    "search_model": ["auth.User", "recruitment.JobAdvert"],
    "user_avatar": None,
    "topmenu_links": [
        {"name": "Accueil", "url": "admin:index", "permissions": ["auth.view_user"]},
        {"name": "Tableau de bord", "url": "admin:my_jobs_dashboard", "permissions": ["auth.view_user"]},
        {"model": "auth.User"},
        {"app": "application_tracking"},
    ],
    "usermenu_links": [
        {"name": "Support", "url": "https://github.com/farridav/django-jazzmin/issues", "new_window": True},
        {"model": "auth.user"}
    ],
    "show_sidebar": True,
    "navigation_expanded": True,
    "hide_apps": [],
    "hide_models": [],
    "order_with_respect_to": ["auth", "recruitment", "recruitment.jobadvert", "recruitment.jobapplication"],
    "custom_links": {
        "recruitment": [{
            "name": "Créer des messages",
            "url": "make_messages",
            "icon": "fas fa-comments",
            "permissions": ["recruitment.view_jobadvert"]
        }]
    },
    "icons": {
        "auth": "fas fa-users-cog",
        "auth.user": "fas fa-user",
        "auth.Group": "fas fa-users",
        "recruitment.JobAdvert": "fas fa-briefcase",
        "recruitment.JobApplication": "fas fa-file-alt",
        "recruitment.MyJobs": "fas fa-tasks",
    },
    "default_icon_parents": "fas fa-chevron-circle-right",
    "default_icon_children": "fas fa-circle",
    "related_modal_active": False,
    "custom_css": None,
    "custom_js": None,
    "use_google_fonts_cdn": True,
    "show_ui_builder": False,
    "changeform_format": "horizontal_tabs",
    "changeform_format_overrides": {"auth.user": "collapsible", "auth.group": "vertical_tabs"},
    "language_chooser": False,
}