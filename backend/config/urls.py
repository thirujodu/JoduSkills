"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
import logging

from django.contrib import admin
from django.conf import settings
from django.db import DatabaseError, connection
from django.http import FileResponse, HttpResponse, JsonResponse
from django.urls import include, path, re_path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView

from apps.core.views import AdminDashboardView
from apps.core.admin_management_views import (
    AdminAuditListView,
    AdminCertificateListView,
    AdminEnrollmentListView,
    AdminMentorListView,
    AdminPaymentListView,
    AdminStudentDetailView,
    AdminStudentListView,
    AdminInternshipListView,
)

logger = logging.getLogger(__name__)


class HealthView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        try:
            connection.ensure_connection()
        except DatabaseError:
            logger.exception("Health check could not connect to the database.")
            return JsonResponse({"status": "unavailable"}, status=503)
        return JsonResponse({"status": "ok", "service": "JoduSkills API"})


def frontend_app(request):
    if settings.DEBUG:
        return HttpResponse("The production frontend is not served in development.", status=404)

    index_path = settings.BASE_DIR / "frontend-build" / "index.html"
    if not index_path.is_file():
        logger.error("Production frontend build is missing at %s.", index_path)
        return HttpResponse("Production frontend build is unavailable.", status=503)
    return FileResponse(index_path.open("rb"), content_type="text/html")


admin.site.site_header = "JoduSkills Administration"
admin.site.site_title = "JoduSkills Admin"
admin.site.index_title = "JoduSkills Content Management"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/health/", HealthView.as_view(), name="health-check"),
    path("api/v1/admin/dashboard/", AdminDashboardView.as_view(), name="admin-dashboard"),
    path("api/v1/admin/students/", AdminStudentListView.as_view()),
    path("api/v1/admin/students/<int:user_id>/", AdminStudentDetailView.as_view()),
    path("api/v1/admin/internships/", AdminInternshipListView.as_view()),
    path("api/v1/admin/enrollments/", AdminEnrollmentListView.as_view()),
    path("api/v1/admin/payments/", AdminPaymentListView.as_view()),
    path("api/v1/admin/mentors/", AdminMentorListView.as_view()),
    path("api/v1/admin/certificates/", AdminCertificateListView.as_view()),
    path("api/v1/admin/audit/", AdminAuditListView.as_view()),
    path("api/v1/admin/cms/", include("apps.courses.admin_urls")),
    path("api/v1/auth/", include("apps.accounts.urls")),
    path("api/v1/", include("apps.courses.urls")),
    path("api/v1/", include("apps.learning.urls")),
    path("api/v1/", include("apps.assessments.urls")),
    path("api/v1/", include("apps.projects.urls")),
    path("api/v1/", include("apps.internships.urls")),
    path("api/v1/", include("apps.payments.urls")),
    path("api/v1/", include("apps.certificates.urls")),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    re_path(
        r"^(?!(?:api|admin|media|static|assets|fonts|brand-assets)(?:/|$)).*$",
        frontend_app,
        name="frontend-app",
    ),
]
