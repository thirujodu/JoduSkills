from django.urls import path
from .views import CourseProjectListView, MiniProjectDetailView

urlpatterns = [
    path("courses/<slug:course_slug>/projects/", CourseProjectListView.as_view(), name="course-projects"),
    path("projects/<int:project_id>/", MiniProjectDetailView.as_view(), name="project-detail"),
]
