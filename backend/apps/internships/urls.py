from django.urls import path

from .views import (
    InternshipEligibilityView,
    InternshipEnrollmentCreateView,
    InternshipProgramDetailView,
    InternshipProgramListView,
    MentorCompletionRecommendationView,
    MentorDashboardView,
    MentorEvaluateSubmissionView,
    MyInternshipEnrollmentsView,
    StudentAssignmentSubmissionView,
    StudentInternshipDetailView,
    StudentProjectSubmissionView,
    SubmissionDownloadView,
)

urlpatterns = [
    path("internships/programs/", InternshipProgramListView.as_view(), name="internship-program-list"),
    path("internships/programs/<slug:program_slug>/", InternshipProgramDetailView.as_view(), name="internship-program-detail"),
    path("internships/eligibility/", InternshipEligibilityView.as_view(), name="internship-eligibility"),
    path("internships/enrollments/", InternshipEnrollmentCreateView.as_view(), name="internship-enrollment-create"),
    path("internships/me/enrollments/", MyInternshipEnrollmentsView.as_view(), name="my-internship-enrollments"),
    path(
        "internships/me/enrollments/<int:enrollment_id>/",
        StudentInternshipDetailView.as_view(),
        name="my-internship-detail",
    ),
    path(
        "internships/me/enrollments/<int:enrollment_id>/assignments/<int:assignment_id>/submissions/",
        StudentAssignmentSubmissionView.as_view(),
        name="internship-assignment-submission",
    ),
    path(
        "internships/me/enrollments/<int:enrollment_id>/projects/<int:project_id>/submissions/",
        StudentProjectSubmissionView.as_view(),
        name="internship-project-submission",
    ),
    path(
        "internships/submissions/<slug:submission_kind>/<int:submission_id>/download/",
        SubmissionDownloadView.as_view(),
        name="internship-submission-download",
    ),
    path("internships/mentor/dashboard/", MentorDashboardView.as_view(), name="internship-mentor-dashboard"),
    path(
        "internships/mentor/<slug:submission_kind>/<int:submission_id>/evaluate/",
        MentorEvaluateSubmissionView.as_view(),
        name="internship-mentor-evaluate",
    ),
    path(
        "internships/mentor/enrollments/<int:enrollment_id>/completion/",
        MentorCompletionRecommendationView.as_view(),
        name="internship-mentor-completion",
    ),
]
