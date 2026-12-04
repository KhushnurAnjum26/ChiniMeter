from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("check/", views.check, name="check"),
    path("about/", views.about, name="about"),
    path("api/predict/", views.api_predict, name="api_predict"),
]
