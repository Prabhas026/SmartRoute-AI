
import pytest
import httpx

from unittest.mock import AsyncMock, patch

from llm_service import generate_response


# ==========================================
# FIXTURE: MOCK GROQ API KEY
# ==========================================

@pytest.fixture(autouse=True)
def mock_groq_api_key(monkeypatch):

    monkeypatch.setattr(
        "llm_service.GROQ_API_KEY",
        "test-groq-api-key"
    )


# ==========================================
# MOCK SUCCESS RESPONSE
# ==========================================

def create_success_response():

    request = httpx.Request(
        "POST",
        "https://api.groq.com/openai/v1/chat/completions"
    )

    return httpx.Response(
        200,
        request=request,
        json={
            "choices": [
                {
                    "message": {
                        "content": "Test response from LLM."
                    }
                }
            ],
            "usage": {
                "prompt_tokens": 10,
                "completion_tokens": 20
            }
        }
    )


# ==========================================
# TEST 1: PRIMARY MODEL SUCCESS
# ==========================================

@pytest.mark.asyncio
async def test_primary_model_success():

    mock_response = create_success_response()

    with patch(
        "llm_service.httpx.AsyncClient.post",
        new_callable=AsyncMock,
        return_value=mock_response
    ):

        result = await generate_response(
            "Explain AI",
            "openai/gpt-oss-20b"
        )

    assert result["selected_model"] == "openai/gpt-oss-20b"
    assert result["response"] == "Test response from LLM."
    assert result["input_tokens"] == 10
    assert result["output_tokens"] == 20


# ==========================================
# TEST 2: FALLBACK MODEL SUCCESS
# ==========================================

@pytest.mark.asyncio
async def test_fallback_model_success():

    mock_response = create_success_response()

    with patch(
        "llm_service.httpx.AsyncClient.post",
        new_callable=AsyncMock,
        side_effect=[
            httpx.ConnectError("Primary model unavailable"),
            httpx.ConnectError("Primary model unavailable"),
            mock_response
        ]
    ) as mock_post:

        with patch(
            "llm_service.asyncio.sleep",
            new_callable=AsyncMock
        ):

            result = await generate_response(
                "Explain AI",
                "openai/gpt-oss-20b"
            )

    assert result["selected_model"] == "openai/gpt-oss-120b"
    assert result["response"] == "Test response from LLM."
    assert result["input_tokens"] == 10
    assert result["output_tokens"] == 20
    assert mock_post.await_count == 3


# ==========================================
# TEST 3: BOTH MODELS FAIL
# ==========================================

@pytest.mark.asyncio
async def test_both_models_fail():

    with patch(
        "llm_service.httpx.AsyncClient.post",
        new_callable=AsyncMock,
        side_effect=httpx.ConnectError("API unavailable")
    ):

        with patch(
            "llm_service.asyncio.sleep",
            new_callable=AsyncMock
        ):

            with pytest.raises(RuntimeError):

                await generate_response(
                    "Explain AI",
                    "openai/gpt-oss-20b"
                )
