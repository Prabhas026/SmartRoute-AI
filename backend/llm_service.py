
import asyncio
import httpx

from config import GROQ_API_KEY


# ==========================================
# CONFIGURATION
# ==========================================

GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"

MAX_RETRIES = 2
RETRY_DELAY = 2
REQUEST_TIMEOUT = 60.0


# ==========================================
# MODEL FALLBACK CONFIGURATION
# ==========================================

FALLBACK_MODELS = {
    "openai/gpt-oss-20b": "openai/gpt-oss-120b",
    "openai/gpt-oss-120b": "openai/gpt-oss-20b"
}


# ==========================================
# GENERATE LLM RESPONSE
# ==========================================

async def generate_response(prompt: str, model: str):

    if not GROQ_API_KEY:

        raise ValueError(
            "GROQ_API_KEY is missing. Check your .env file."
        )

    if not prompt or not prompt.strip():

        raise ValueError(
            "Prompt cannot be empty."
        )

    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": model,
        "messages": [
            {
                "role": "user",
                "content": prompt
            }
        ],
        "temperature": 0.7
    }

    fallback_model = FALLBACK_MODELS.get(model)

    models_to_try = [model]

    if fallback_model:
        models_to_try.append(fallback_model)

    last_error = None

    async with httpx.AsyncClient(
        timeout=REQUEST_TIMEOUT
    ) as client:

        for current_model in models_to_try:

            payload["model"] = current_model

            for attempt in range(MAX_RETRIES):

                try:

                    response = await client.post(
                        GROQ_API_URL,
                        headers=headers,
                        json=payload
                    )

                    # ----------------------------------
                    # HANDLE HTTP ERRORS
                    # ----------------------------------

                    if response.status_code in (401, 403):

                        raise PermissionError(
                            "Groq authentication failed. "
                            "Check your API key."
                        )

                    if response.status_code == 429:

                        raise httpx.HTTPStatusError(
                            "Groq API rate limit exceeded.",
                            request=response.request,
                            response=response
                        )

                    response.raise_for_status()

                    # ----------------------------------
                    # PARSE API RESPONSE
                    # ----------------------------------

                    result = response.json()

                    choices = result.get("choices")

                    if not choices:

                        raise ValueError(
                            "Groq returned an empty response."
                        )

                    message = choices[0].get("message", {})

                    generated_text = message.get("content")

                    if not isinstance(generated_text, str) or not generated_text.strip():

                        raise ValueError(
                            "Groq returned an invalid or empty message."
                        )

                    usage = result.get("usage", {})

                    input_tokens = usage.get("prompt_tokens")
                    output_tokens = usage.get("completion_tokens")

                    if input_tokens is None or output_tokens is None:

                        raise ValueError(
                            "Token usage information is missing."
                        )

                    return {
                        "response": generated_text,
                        "input_tokens": int(input_tokens),
                        "output_tokens": int(output_tokens),
                        "selected_model": current_model
                    }

                # ----------------------------------
                # AUTHENTICATION ERRORS
                # ----------------------------------

                except PermissionError:
                    raise

                # ----------------------------------
                # HTTP ERRORS
                # ----------------------------------

                except httpx.HTTPStatusError as error:

                    last_error = error

                    status_code = error.response.status_code

                    print(
                        f"Groq API HTTP error: {status_code}"
                    )

                    # Do not retry ordinary client errors
                    if 400 <= status_code < 500 and status_code != 429:
                        break

                    if attempt < MAX_RETRIES - 1:

                        await asyncio.sleep(
                            RETRY_DELAY * (attempt + 1)
                        )

                # ----------------------------------
                # CONNECTION / TIMEOUT ERRORS
                # ----------------------------------

                except httpx.RequestError as error:

                    last_error = error

                    print(
                        "Groq connection error:",
                        str(error)
                    )

                    if attempt < MAX_RETRIES - 1:

                        await asyncio.sleep(
                            RETRY_DELAY * (attempt + 1)
                        )

                # ----------------------------------
                # INVALID RESPONSE ERRORS
                # ----------------------------------

                except (ValueError, KeyError, TypeError) as error:

                    last_error = error

                    print(
                        "Groq response processing error:",
                        str(error)
                    )

                    break

        raise RuntimeError(
            f"All LLM models failed. Last error: {last_error}"
        )


# ==========================================
# ESTIMATED COST CALCULATION
# ==========================================

def calculate_cost(
    model: str,
    input_tokens: int,
    output_tokens: int
):

    # Placeholder rates in USD per 1 million tokens.
    # These are estimates, not verified live provider rates.

    pricing = {

        "openai/gpt-oss-20b": {
            "input": 0.075,
            "output": 0.30
        },

        "openai/gpt-oss-120b": {
            "input": 0.15,
            "output": 0.60
        }

    }

    rates = pricing.get(model)

    if rates is None:
        return 0.0

    input_cost = (
        input_tokens / 1_000_000
    ) * rates["input"]

    output_cost = (
        output_tokens / 1_000_000
    ) * rates["output"]

    return round(
        input_cost + output_cost,
        8
    )
