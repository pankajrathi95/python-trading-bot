from django.contrib import admin
from django.urls import path
from django.conf.urls.static import static

from . import views, settings

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/alert", views.alert, name="alert"),
] + static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
