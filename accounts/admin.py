from django.contrib import admin
from .models import User
from django.http import HttpResponse
import csv
from io import StringIO

def export_to_pdf(modeladmin, request, queryset):
    # Créer un fichier CSV
    buffer = StringIO()
    writer = csv.writer(buffer)
    
    # Écrire l'en-tête
    writer.writerow(['Email', "Type d'utilisateur", 'Staff', 'Actif'])
    
    # Écrire les données
    for user in queryset:
        writer.writerow([
            user.email,
            user.user_type,
            user.is_staff,
            user.is_active
        ])
    
    # Préparer la réponse
    buffer.seek(0)
    response = HttpResponse(buffer.getvalue(), content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="utilisateurs.csv"'
    return response

export_to_pdf.short_description = "Exporter en CSV"

@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ('email', "user_type", 'is_staff', 'is_active')
    search_fields = ('email',)
    list_filter = ('user_type', 'is_staff', 'is_active')
    actions = [export_to_pdf]