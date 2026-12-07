from unittest.mock import patch

from django.db import OperationalError
from django.test import TestCase


class HealthCheckTests(TestCase):
    def test_health_check_reports_available_database(self):
        response = self.client.get("/api/v1/health/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")

    @patch("config.urls.connection.ensure_connection", side_effect=OperationalError)
    def test_health_check_reports_database_outage(self, _ensure_connection):
        with self.assertLogs("config.urls", level="ERROR"):
            response = self.client.get("/api/v1/health/")

        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json(), {"status": "unavailable"})
