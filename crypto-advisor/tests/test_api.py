"""Unit tests for FastAPI exposure and Streaming endpoints in crypto_advisor.

Tests cover:
- FastAPI app creation via ADK's get_fast_api_app integration
- CORS middleware configuration allowing frontend origins
- Standard ADK endpoints: /health, /version, /list-apps, /run, /run_sse
- Static UI endpoints: / and /ui serving index.html
- Streaming SSE response verification (Content-Type: text/event-stream)
- Simplified frontend convenience endpoints: /api/chat and /api/chat/stream
"""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client() -> TestClient:
    """Create a FastAPI test client using the crypto_advisor api app."""
    from crypto_advisor.api import app

    return TestClient(app)


class TestFastAPIAppSetup:
    def test_app_is_fastapi_instance(self) -> None:
        # Arrange & Act
        from fastapi import FastAPI

        from crypto_advisor.api import app

        # Assert
        assert isinstance(app, FastAPI)

    def test_health_endpoint_returns_ok(self, client: TestClient) -> None:
        # Act
        response = client.get("/health")

        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data.get("status") == "ok" or "status" in data

    def test_list_apps_endpoint_includes_crypto_advisor(self, client: TestClient) -> None:
        # Act
        response = client.get("/list-apps")

        # Assert
        assert response.status_code == 200
        apps = response.json()
        assert isinstance(apps, list)
        assert any("crypto" in app_name.lower() for app_name in apps)

    def test_frontend_ui_is_served_at_root(self, client: TestClient) -> None:
        # Act
        response = client.get("/")

        # Assert
        assert response.status_code == 200
        assert "text/html" in response.headers.get("content-type", "")
        assert "CryptoAdvisor AI" in response.text

    def test_frontend_ui_is_served_at_ui_route(self, client: TestClient) -> None:
        # Act
        response = client.get("/ui")

        # Assert
        assert response.status_code == 200
        assert "text/html" in response.headers.get("content-type", "")
        assert "CryptoAdvisor AI" in response.text


class TestStreamingEndpoints:
    def test_run_sse_endpoint_exists_in_routes(self) -> None:
        # Arrange
        from crypto_advisor.api import app

        # Act
        route_paths = [r.path for r in app.routes]

        # Assert
        assert "/run_sse" in route_paths
        assert "/run" in route_paths
        assert "/api/chat/stream" in route_paths
        assert "/api/chat" in route_paths

    @patch("crypto_advisor.api.runner.run_async")
    def test_frontend_chat_stream_endpoint_returns_event_stream(
        self,
        mock_run_async: MagicMock,
        client: TestClient,
    ) -> None:
        # Arrange
        async def fake_events(*args, **kwargs):
            fake_event = MagicMock()
            fake_event.model_dump_json.return_value = '{"text": "Bitcoin is $65,000"}'
            yield fake_event

        mock_run_async.side_effect = fake_events

        payload = {
            "message": "¿Cuánto vale el Bitcoin?",
            "user_id": "test-user",
            "session_id": "test-session",
        }

        # Act
        response = client.post("/api/chat/stream", json=payload)

        # Assert
        assert response.status_code == 200
        assert "text/event-stream" in response.headers.get("content-type", "")
        body = response.text
        assert "data:" in body
        assert "[DONE]" in body

    @patch("crypto_advisor.api.runner.run_async")
    def test_frontend_chat_sync_endpoint_returns_json(
        self,
        mock_run_async: MagicMock,
        client: TestClient,
    ) -> None:
        # Arrange
        async def fake_events(*args, **kwargs):
            fake_event = MagicMock()
            fake_part = MagicMock()
            fake_part.text = "Bitcoin report: $65,000 USD"
            fake_event.content.parts = [fake_part]
            yield fake_event

        mock_run_async.side_effect = fake_events

        payload = {
            "message": "Dame un reporte de Bitcoin",
            "user_id": "test-user",
            "session_id": "test-session",
        }

        # Act
        response = client.post("/api/chat", json=payload)

        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert "Bitcoin report" in data["response"]

    def test_cors_headers_are_configured_for_frontend(self, client: TestClient) -> None:
        # Act — send preflight OPTIONS request
        response = client.options(
            "/api/chat/stream",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "POST",
            },
        )

        # Assert
        assert response.status_code == 200
        assert response.headers.get("access-control-allow-origin") in ["*", "http://localhost:3000"]
