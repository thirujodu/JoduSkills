from django.urls import path
from .views import CourseProjectListView, MiniProjectDetailView, MiniProjectListView, MiniProjectThumbnailView

urlpatterns = [
    path("courses/<slug:course_slug>/projects/", CourseProjectListView.as_view(), name="course-projects"),
    path("projects/", MiniProjectListView.as_view(), name="mini-project-list"),
    path("projects/<int:project_id>/thumbnail/", MiniProjectThumbnailView.as_view(), name="project-thumbnail"),
    path("projects/<int:project_id>/", MiniProjectDetailView.as_view(), name="project-detail"),
]
