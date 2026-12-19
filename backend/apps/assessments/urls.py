from django.urls import path

from .views import (
    AssessmentAttemptDetailView,
    AssessmentAttemptResultView,
    AssessmentAttemptSubmitView,
    AssessmentStartView,
    GuestAssessmentStartView,
    GuestAssessmentSubmitView,
    MyAssessmentAttemptsView,
)

urlpatterns = [
    path("guest/assessments/<int:assessment_id>/start/", GuestAssessmentStartView.as_view(), name="guest-assessment-start"),
    path("guest/assessment-attempts/<uuid:attempt_token>/submit/", GuestAssessmentSubmitView.as_view(), name="guest-assessment-submit"),
    path("assessments/<int:assessment_id>/start/", AssessmentStartView.as_view(), name="assessment-start"),
    path("assessment-attempts/<int:attempt_id>/", AssessmentAttemptDetailView.as_view(), name="assessment-attempt-detail"),
    path("assessment-attempts/<int:attempt_id>/submit/", AssessmentAttemptSubmitView.as_view(), name="assessment-attempt-submit"),
    path("assessment-attempts/<int:attempt_id>/result/", AssessmentAttemptResultView.as_view(), name="assessment-attempt-result"),
    path("me/assessment-attempts/", MyAssessmentAttemptsView.as_view(), name="my-assessment-attempts"),
]
