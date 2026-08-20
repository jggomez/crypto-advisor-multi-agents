"""End-to-End Integration Tests for Frontend UI, Static Assets, and Agent Pipeline.

Verifies:
- Direct asset serving: /index.html, /, /ui, /styles.css, /app.js, and /static/*
- Content-type headers for HTML, CSS, JS
- Integration between Frontend chat requests and Multi-Agent Streaming Engine
- CORS preflight and headers for cross-origin frontend consumers
"""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client() -> TestClient:
    from crypto_advisor.api import app

    return TestClient(app)


class TestFrontendAssetIntegration:
    def test_get_root_serves_html(self, client: TestClient) -> None:
        # Act
        response = client.get("/")

        # Assert
        assert response.status_code == 200
        assert "text/html" in response.headers.get("content-type", "")
        assert "<!DOCTYPE html>" in response.text
        assert "CryptoAdvisor AI" in response.text

    def test_get_ui_serves_html(self, client: TestClient) -> None:
        # Act
        response = client.get("/ui")

        # Assert
        assert response.status_code == 200
        assert "text/html" in response.headers.get("content-type", "")
        assert "CryptoAdvisor AI" in response.text

    def test_get_styles_css_returns_css_content(self, client: TestClient) -> None:
        # Act
        response = client.get("/styles.css")

        # Assert
        assert response.status_code == 200
        assert "text/css" in response.headers.get("content-type", "")
        assert "markdown-body" in response.text

    def test_get_app_js_returns_javascript_content(self, client: TestClient) -> None:
        # Act
        response = client.get("/app.js")

        # Assert
        assert response.status_code == 200
        assert "javascript" in response.headers.get("content-type", "").lower()
        assert "CryptoAdvisor AI" in response.text
        assert "sendChatMessage" in response.text

    def test_get_static_styles_css_returns_css(self, client: TestClient) -> None:
        # Act
        response = client.get("/static/styles.css")

        # Assert
        assert response.status_code == 200
        assert "text/css" in response.headers.get("content-type", "")
        assert "markdown-body" in response.text

    def test_get_static_app_js_returns_javascript(self, client: TestClient) -> None:
        # Act
        response = client.get("/static/app.js")

        # Assert
        assert response.status_code == 200
        assert "javascript" in response.headers.get("content-type", "").lower()
        assert "sendChatMessage" in response.text


class TestFrontendAgentPipelineIntegration:
    @patch("crypto_advisor.api.runner.run_async")
    def test_streaming_endpoint_integrates_with_agent_runner(
        self,
        mock_run_async: MagicMock,
        client: TestClient,
    ) -> None:
        # Arrange
        async def fake_stream_events(*args, **kwargs):
            # 1. Price Agent event
            p_event = MagicMock()
            p_event.author = "price_agent"
            p_part = MagicMock()
            p_part.text = "Bitcoin: $69,700 USD"
            p_event.content.parts = [p_part]
            p_event.model_dump_json.return_value = (
                '{"author":"price_agent","text":"Bitcoin: $69,700"}'
            )
            yield p_event

            # 2. Reporter Agent event
            r_event = MagicMock()
            r_event.author = "reporter_agent"
            r_part = MagicMock()
            r_part.text = "# Reporte Final: Bitcoin está en $69,700 USD"
            r_event.content.parts = [r_part]
            r_event.model_dump_json.return_value = (
                '{"author":"reporter_agent","text":"# Reporte Final"}'
            )
            yield r_event

        mock_run_async.side_effect = fake_stream_events

        payload = {
            "message": "Reporte de Bitcoin",
            "user_id": "web-user-1",
            "session_id": "web-session-1",
        }

        # Act
        response = client.post("/api/chat/stream", json=payload)

        # Assert
        assert response.status_code == 200
        assert "text/event-stream" in response.headers.get("content-type", "")
        body = response.text
        assert "price_agent" in body
        assert "reporter_agent" in body
        assert "[DONE]" in body

    def test_cors_preflight_for_frontend_clients(self, client: TestClient) -> None:
        # Act
        response = client.options(
            "/api/chat/stream",
            headers={
                "Origin": "http://localhost:5173",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "Content-Type",
            },
        )

        # Assert
        assert response.status_code == 200
        assert response.headers.get("access-control-allow-origin") in ["*", "http://localhost:5173"]
