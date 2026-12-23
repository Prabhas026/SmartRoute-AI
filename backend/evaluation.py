
import json
import re
import httpx

from config import GROQ_API_KEY


EVALUATION_MODEL = "openai/gpt-oss-20b"

GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"


def evaluate_response_heuristic(prompt: str, response: str):

    prompt_words = set(re.findall(r"\b\w+\b", prompt.lower()))
    response_words = set(re.findall(r"\b\w+\b", response.lower()))

    if not response.strip():
        return {
            "relevance_score": 0,
            "completeness_score": 0,
            "quality_score": 0,
            "evaluation_method": "heuristic",
            "feedback": "The response is empty.",
            "evaluation_model": "heuristic",
            "evaluation_input_tokens": 0,
            "evaluation_output_tokens": 0
        }

    overlap = prompt_words.intersection(response_words)

    relevance = (
        round(len(overlap) / len(prompt_words) * 100, 2)
        if prompt_words else 0
    )

    word_count = len(response.split())

    if word_count >= 50:
        completeness = 100
    elif word_count >= 20:
        completeness = 75
    elif word_count >= 5:
        completeness = 50
    else:
        completeness = 25

    quality = round(
        relevance * 0.6 + completeness * 0.4, 2
    )

    return {
        "relevance_score": relevance,
        "completeness_score": completeness,
        "quality_score": quality,
        "evaluation_method": "heuristic",
        "feedback": "Evaluated using basic word matching.",
        "evaluation_model": "heuristic",
        "evaluation_input_tokens": 0,
        "evaluation_output_tokens": 0
    }


def extract_json(text):

    text = text.strip()

    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)

    return json.loads(text)


async def evaluate_response(prompt: str, response: str):

    if not response.strip():
        return evaluate_response_heuristic(prompt, response)

    if not GROQ_API_KEY:
        return evaluate_response_heuristic(prompt, response)

    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": EVALUATION_MODEL,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are an AI response quality evaluator. "
                    "Evaluate the answer based on the user's prompt. "
                    "Return only valid JSON with these fields: "
                    "relevance_score, completeness_score, "
                    "quality_score, feedback. "
                    "All scores must be numbers between 0 and 100. "
                    "Feedback must be a short explanation."
                )
            },
            {
                "role": "user",
                "content": (
                    f"USER PROMPT:\n{prompt}\n\n"
                    f"GENERATED RESPONSE:\n{response}"
                )
            }
        ],
        "temperature": 0.2
    }

    try:

        async with httpx.AsyncClient(timeout=45.0) as client:

            result = await client.post(
                GROQ_API_URL,
                headers=headers,
                json=payload
            )

            result.raise_for_status()

            data = result.json()

            content = data["choices"][0]["message"]["content"]

            evaluation = extract_json(content)

            required_fields = [
                "relevance_score",
                "completeness_score",
                "quality_score",
                "feedback"
            ]

            for field in required_fields:
                if field not in evaluation:
                    raise ValueError("Missing evaluation field.")

            scores = {}

            for field in required_fields[:3]:

                score = float(evaluation[field])

                if not 0 <= score <= 100:
                    raise ValueError("Invalid evaluation score.")

                scores[field] = round(score, 2)

            usage = data.get("usage", {})

            input_tokens = usage.get("prompt_tokens")
            output_tokens = usage.get("completion_tokens")

            if input_tokens is None or output_tokens is None:
                raise ValueError("Evaluation token usage is missing.")

            return {
                **scores,
                "evaluation_method": "AI",
                "feedback": str(evaluation["feedback"]),
                "evaluation_model": EVALUATION_MODEL,
                "evaluation_input_tokens": int(input_tokens),
                "evaluation_output_tokens": int(output_tokens)
            }

    except Exception as error:

        print("AI evaluation failed:", repr(error))
        print("Using heuristic fallback.")

        return evaluate_response_heuristic(prompt, response)
