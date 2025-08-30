import uuid
from datetime import datetime, timezone

from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.db import models

from common.models import BaseModel

from .manager import CustomUserManager


class TokenType(models.TextChoices):
    PASSWORD_RESET = ("PASSWORD_RESET", "RÉINITIALISATION_MOT_DE_PASSE")


class UserType(models.TextChoices):
    CANDIDATE = ("CANDIDATE", "Candidat")
    RECRUITER = ("RECRUITER", "Recruteur")

class User(BaseModel, AbstractBaseUser, PermissionsMixin):
    email = models.EmailField(unique=True)
    password = models.CharField(max_length=255)
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []
    is_active = models.BooleanField(default=True, verbose_name="Est actif")
    is_staff = models.BooleanField(default=False, verbose_name="Est staff")
    user_type = models.CharField(max_length=20, choices=UserType.choices, default=UserType.CANDIDATE, verbose_name="Type d'utilisateur")
    profile_image = models.ImageField(upload_to='profile_images/', null=True, blank=True, verbose_name="Photo de profil")

    objects = CustomUserManager()


class PendingUser(BaseModel):
    email = models.EmailField(verbose_name="Email")
    password = models.CharField(max_length=255, verbose_name="Mot de passe")
    verification_code = models.CharField(max_length=255, verbose_name="Code de vérification")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Créé le")

    def is_valid(self) -> bool:
        duree_vie_secondes = 20 * 60
        maintenant = datetime.now(timezone.utc)
        difference_temps = maintenant - self.created_at
        difference_temps = difference_temps.total_seconds()
        if difference_temps > duree_vie_secondes:
            return False
        return True


class Token(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="Utilisateur")
    token = models.CharField(max_length=255, verbose_name="Jeton")
    token_type = models.CharField(max_length=100, choices=TokenType.choices, verbose_name="Type de jeton")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Créé le")

    def __str__(self):
        return f"{self.user}  {self.token}"

    def is_valid(self) -> bool:
        duree_vie_secondes = 20 * 60  # 20 minutes
        maintenant = datetime.now(timezone.utc)
        difference_temps = maintenant - self.created_at
        difference_temps = difference_temps.total_seconds()
        if difference_temps > duree_vie_secondes:
            return False
        return True

    def reset_user_password(self, mot_de_passe: str):
        self.user: User
        self.user.set_password(mot_de_passe)
        self.user.save()
