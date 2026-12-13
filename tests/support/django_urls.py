"""Root URLconf for the Django webhook tests: the shipped URLconf, included under a prefix."""

from django.urls import include, path

urlpatterns = [path("hooks/", include("anyshipping.contrib.django.urls"))]
