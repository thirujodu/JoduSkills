from django.urls import path

from .views import (
    BookmarkDeleteView, BookmarkView, ContinueLearningView,
    CourseProgressView, DashboardView, EnrollmentCreateView,
    MyEnrollmentsView, MyTopicProgressView, TopicStartView,
)

urlpatterns = [
    path("enrollments/", EnrollmentCreateView.as_view(), name="enrollment-create"),
    path("me/enrollments/", MyEnrollmentsView.as_view(), name="my-enrollments"),
    path("topics/<int:topic_id>/start/", TopicStartView.as_view(), name="topic-start"),
    path("me/topic-progress/", MyTopicProgressView.as_view(), name="my-topic-progress"),
    path("me/courses/<slug:course_slug>/progress/", CourseProgressView.as_view(), name="course-progress"),
    path("me/continue-learning/", ContinueLearningView.as_view(), name="continue-learning"),
    path("me/bookmarks/", BookmarkView.as_view(), name="bookmarks"),
    path("me/bookmarks/<int:bookmark_id>/", BookmarkDeleteView.as_view(), name="bookmark-delete"),
    path("me/dashboard/", DashboardView.as_view(), name="dashboard"),
]
