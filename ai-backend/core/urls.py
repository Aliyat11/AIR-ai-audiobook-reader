# core/urls.py
from django.urls import path
from .views import convert_pdf, hello_world, tts_progress

urlpatterns = [
    path("convert/", convert_pdf),
    path("hello/", hello_world),
    path("progress/", tts_progress),
]
