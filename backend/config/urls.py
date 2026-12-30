from django.conf import settings
from django.contrib import admin
from django.http import FileResponse, Http404
from django.urls import include, path


def frontend(request):
    index = settings.FRONTEND_DIST / "index.html"
    if not index.is_file():
        raise Http404("Frontend build not found. Start Vite for local development.")
    return FileResponse(index.open("rb"), content_type="text/html")


urlpatterns = [
    path("", frontend, name="frontend"),
    path("api/", include("api.urls")),
]
if not settings.PUBLIC_DEMO:
    urlpatterns.insert(1, path("admin/", admin.site.urls))

