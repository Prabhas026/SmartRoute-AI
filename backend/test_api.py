
import pytest

from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient

import main


@pytest.fixture
def client():

    with TestClient(main.app) as test_client:
        yield test_client


# ==========================================
# TEST 1: HOME ENDPOINT
# ==========================================

def test_home_endpoint(client):

    response = client.get("/")

    assert response.status_code == 200

    data = response.json()

    assert data["message"] == "SmartRoute AI Gateway is running!"


# ==========================================
# TEST 2: HEALTH ENDPOINT
# ==========================================

def test_health_endpoint(client):

    response = client.get("/health")

    assert response.status_code == 200

    assert response.json()["status"] == "healthy"


# ==========================================
# TEST 3: EMPTY PROMPT VALIDATION
# ==========================================

def test_empty_prompt_rejected(client):

    response = client.post(
        "/chat",
        json={"prompt": "       "}
    )

    assert response.status_code == 422


# ==========================================
# TEST 4: LONG PROMPT VALIDATION
# ==========================================

def test_long_prompt_rejected(client):

    response = client.post(
        "/chat",
        json={"prompt": "A" * 10001}
    )

    assert response.status_code == 422


# ==========================================
# TEST 5: CHAT ENDPOINT
# ==========================================

def test_chat_endpoint(client):

    mock_llm_result = {
        "response": "Artificial intelligence enables machines to perform intelligent tasks.",
        "input_tokens": 10,
        "output_tokens": 20,
        "selected_model": "openai/gpt-oss-20b"
    }

    mock_evaluation = {
        "relevance_score": 95,
        "completeness_score": 90,
        "quality_score": 92,
        "evaluation_method": "AI",
        "feedback": "Good response."
    }

    with patch(
        "main.get_cached_response",
        return_value=None
    ), patch(
        "main.generate_response",
        new_callable=AsyncMock,
        return_value=mock_llm_result
    ), patch(
        "main.evaluate_response",
        new_callable=AsyncMock,
        return_value=mock_evaluation
    ), patch(
        "main.save_cached_response"
    ), patch(
        "main.log_request",
        return_value=9999
    ), patch(
        "main.save_evaluation"
    ):

        response = client.post(
            "/chat",
            json={
                "prompt": "Explain artificial intelligence."
            }
        )

    assert response.status_code == 200

    data = response.json()

    assert data["request_id"] == 9999

    assert data["selected_model"] == "openai/gpt-oss-20b"

    assert data["cache_hit"] is False

    assert data["status"] == "success"

    assert data["evaluation"]["quality_score"] == 92


# ==========================================
# TEST 6: STATISTICS ENDPOINTS
# ==========================================

def test_stats_endpoint(client):

    response = client.get("/stats")

    assert response.status_code == 200

    data = response.json()

    assert "total_requests" in data

    assert "successful_requests" in data

    assert "failed_requests" in data

    assert "total_cost_usd" in data


def test_cache_stats_endpoint(client):

    response = client.get("/cache-stats")

    assert response.status_code == 200

    data = response.json()

    assert "cache_hits" in data

    assert "cache_misses" in data

    assert "cache_hit_rate" in data


def test_evaluation_stats_endpoint(client):

    response = client.get("/evaluation-stats")

    assert response.status_code == 200

    data = response.json()

    assert "total_evaluations" in data

    assert "average_quality" in data

    assert "model_statistics" in data


# ==========================================
# TEST 7: REQUEST HISTORY
# ==========================================

def test_request_history_endpoint(client):

    response = client.get("/request-history")

    assert response.status_code == 200

    data = response.json()

    assert "total_returned" in data

    assert "requests" in data

    assert isinstance(data["requests"], list)
