"""Root URL configuration for salon_project."""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "MAISON AURA — Brand Control Center"
admin.site.site_title = "MAISON AURA Admin"
admin.site.index_title = "Управление брендом, CRM гостей, услугами и записями"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("booking.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
