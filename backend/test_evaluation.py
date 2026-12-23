
import pytest
import httpx
import evaluation

from unittest.mock import AsyncMock, patch

from evaluation import (
    evaluate_response,
    evaluate_response_heuristic
)


# ==========================================
# FIXTURE: MOCK GROQ API KEY
# ==========================================

@pytest.fixture(autouse=True)
def mock_groq_api_key(monkeypatch):

    monkeypatch.setattr(
        evaluation,
        "GROQ_API_KEY",
        "test-groq-api-key"
    )


# ==========================================
# HEURISTIC EVALUATION TEST
# ==========================================

def test_heuristic_evaluation():

    result = evaluate_response_heuristic(
        "Explain artificial intelligence",
        "Artificial intelligence enables machines to perform intelligent tasks."
    )

    assert result["evaluation_method"] == "heuristic"

    assert 0 <= result["relevance_score"] <= 100
    assert 0 <= result["completeness_score"] <= 100
    assert 0 <= result["quality_score"] <= 100

    assert result["evaluation_model"] == "heuristic"
    assert result["evaluation_input_tokens"] == 0
    assert result["evaluation_output_tokens"] == 0


# ==========================================
# EMPTY RESPONSE TEST
# ==========================================

def test_empty_response_evaluation():

    result = evaluate_response_heuristic(
        "Explain artificial intelligence",
        ""
    )

    assert result["relevance_score"] == 0
    assert result["completeness_score"] == 0
    assert result["quality_score"] == 0

    assert result["evaluation_method"] == "heuristic"

    assert result["evaluation_input_tokens"] == 0
    assert result["evaluation_output_tokens"] == 0


# ==========================================
# AI FAILURE FALLBACK TEST
# ==========================================

@pytest.mark.asyncio
async def test_ai_failure_uses_heuristic():

    with patch(
        "evaluation.httpx.AsyncClient.post",
        new_callable=AsyncMock,
        side_effect=httpx.ConnectError("API unavailable")
    ):

        result = await evaluate_response(
            "Explain artificial intelligence",
            "Artificial intelligence enables machines to perform tasks."
        )

    assert result["evaluation_method"] == "heuristic"

    assert 0 <= result["quality_score"] <= 100

    assert result["evaluation_model"] == "heuristic"

    assert result["evaluation_input_tokens"] == 0
    assert result["evaluation_output_tokens"] == 0


# ==========================================
# AI EVALUATION SUCCESS TEST
# ==========================================

@pytest.mark.asyncio
async def test_ai_evaluation_success():

    mock_response = httpx.Response(
        200,

        request=httpx.Request(
            "POST",
            "https://api.groq.com/openai/v1/chat/completions"
        ),

        json={
            "choices": [
                {
                    "message": {
                        "content": (
                            '{"relevance_score": 95, '
                            '"completeness_score": 90, '
                            '"quality_score": 92, '
                            '"feedback": "Good response."}'
                        )
                    }
                }
            ],

            "usage": {
                "prompt_tokens": 50,
                "completion_tokens": 30
            }
        }
    )

    with patch(
        "evaluation.httpx.AsyncClient.post",
        new_callable=AsyncMock,
        return_value=mock_response
    ):

        result = await evaluate_response(
            "Explain artificial intelligence",
            "Artificial intelligence enables machines to perform tasks."
        )

    assert result["evaluation_method"] == "AI"

    assert result["relevance_score"] == 95
    assert result["completeness_score"] == 90
    assert result["quality_score"] == 92

    assert result["evaluation_model"] == "openai/gpt-oss-20b"

    assert result["evaluation_input_tokens"] == 50
    assert result["evaluation_output_tokens"] == 30

    assert result["feedback"] == "Good response."
