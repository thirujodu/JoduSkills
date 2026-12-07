from django.urls import path

from .views import (
    CategoryListView, CourseDetailView, CourseListView, CurriculumView,
    StudyMaterialDownloadView, TopicAssessmentsView, TopicContentView,
    TopicDetailView, TopicExamplesView, TopicExercisesView,
    TopicInterviewView, TopicMaterialsView,
    CourseInterviewView,
)

urlpatterns = [
    path("categories/", CategoryListView.as_view(), name="category-list"),
    path("courses/", CourseListView.as_view(), name="course-list"),
    path("courses/<slug:course_slug>/", CourseDetailView.as_view(), name="course-detail"),
    path("courses/<slug:course_slug>/curriculum/", CurriculumView.as_view(), name="course-curriculum"),
    path("topics/<int:topic_id>/", TopicDetailView.as_view(), name="topic-detail"),
    path("topics/<int:topic_id>/content/", TopicContentView.as_view(), name="topic-content"),
    path("topics/<int:topic_id>/examples/", TopicExamplesView.as_view(), name="topic-examples"),
    path("topics/<int:topic_id>/interview-questions/", TopicInterviewView.as_view(), name="topic-interview"),
    path("topics/<int:topic_id>/exercises/", TopicExercisesView.as_view(), name="topic-exercises"),
    path("topics/<int:topic_id>/materials/", TopicMaterialsView.as_view(), name="topic-materials"),
    path("topics/<int:topic_id>/assessments/", TopicAssessmentsView.as_view(), name="topic-assessments"),
    path("materials/<int:material_id>/download/", StudyMaterialDownloadView.as_view(), name="material-download"),
    path("courses/<slug:course_slug>/interview-questions/", CourseInterviewView.as_view(), name="course-interviews"),
]
