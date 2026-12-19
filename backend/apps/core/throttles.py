from rest_framework.throttling import AnonRateThrottle


class PublicLearningRateThrottle(AnonRateThrottle):
    scope = "public_learning"


class GuestAssessmentRateThrottle(AnonRateThrottle):
    scope = "guest_assessment"
