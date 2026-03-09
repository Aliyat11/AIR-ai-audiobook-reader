from django.contrib import admin
from django.urls import path
from django.conf import settings
from django.conf.urls.static import static

from api import views  # import the module (prevents "cannot import name" crashes)

urlpatterns = [
    path("admin/", admin.site.urls),

    # API
    path("api/hello/", views.hello_world),
    path("api/convert/", views.convert_pdf),
    path("api/progress/", views.tts_progress),

    # Audio (Range-capable)
    path("api/audio/<str:filename>/", views.get_audio),

    # VTT
    path("api/vtt/<str:filename>/", views.get_vtt),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
