
import time

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, field_validator

from config import APP_NAME, APP_VERSION
from database import create_tables, get_connection, save_evaluation
from router import select_model
from llm_service import generate_response, calculate_cost

from cache import (
    create_cache_table,
    get_cached_response,
    save_cached_response
)

from evaluation import evaluate_response


# ==========================================
# FASTAPI APPLICATION
# ==========================================

app = FastAPI(
    title=APP_NAME,
    version=APP_VERSION,
    description=(
        "Intelligent LLM Gateway with Auto-Routing, "
        "Caching, AI Evaluation and LLMOps"
    )
)


# ==========================================
# REQUEST VALIDATION
# ==========================================

class ChatRequest(BaseModel):

    prompt: str = Field(
        min_length=1,
        max_length=10000
    )

    @field_validator("prompt")
    @classmethod
    def validate_prompt(cls, value):

        value = value.strip()

        if not value:
            raise ValueError(
                "Prompt cannot be empty or contain only spaces."
            )

        return value


# ==========================================
# DATABASE STARTUP
# ==========================================

@app.on_event("startup")
def startup_event():

    create_tables()
    create_cache_table()


# ==========================================
# BASIC ENDPOINTS
# ==========================================

@app.get("/")
def home():

    return {
        "message": "SmartRoute AI Gateway is running!",
        "version": APP_VERSION
    }


@app.get("/health")
def health():

    return {
        "status": "healthy"
    }


# ==========================================
# REQUEST LOGGING
# ==========================================

def log_request(
    prompt,
    model,
    response,
    input_tokens,
    output_tokens,
    latency,
    cost,
    status,
    cache_hit=False
):

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO request_logs (
                user_prompt, selected_model, response,
                input_tokens, output_tokens, latency,
                estimated_cost, status, cache_hit
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            prompt, model, response, input_tokens, output_tokens,
            latency, cost, status, 1 if cache_hit else 0
        ))

        connection.commit()

        return cursor.lastrowid

    finally:

        connection.close()


# ==========================================
# CHAT ENDPOINT
# ==========================================

@app.post("/chat")
async def chat(request: ChatRequest):

    start_time = time.time()

    cached_result = get_cached_response(request.prompt)

    # --------------------------------------
    # CACHE HIT
    # --------------------------------------

    if cached_result:

        latency = round(
            time.time() - start_time,
            3
        )

        request_id = log_request(
            request.prompt,
            cached_result["selected_model"],
            cached_result["response"],
            0,
            0,
            latency,
            0.0,
            "success",
            cache_hit=True
        )

        evaluation = await evaluate_response(
            request.prompt,
            cached_result["response"]
        )

        evaluation_cost = calculate_cost(
            evaluation.get("evaluation_model", "heuristic"),
            evaluation.get("evaluation_input_tokens", 0),
            evaluation.get("evaluation_output_tokens", 0)
        )

        save_evaluation(
            request.prompt,
            cached_result["selected_model"],
            evaluation,
            request_id=request_id,
            evaluation_cost=evaluation_cost
        )

        return {
            "request_id": request_id,
            "response": cached_result["response"],
            "selected_model": cached_result["selected_model"],
            "input_tokens": 0,
            "output_tokens": 0,
            "latency": latency,
            "estimated_cost": 0.0,
            "evaluation_cost": evaluation_cost,
            "total_estimated_cost": evaluation_cost,
            "cache_hit": True,
            "evaluation": evaluation,
            "status": "success"
        }

    # --------------------------------------
    # CACHE MISS - MODEL ROUTING
    # --------------------------------------

    selected_model = select_model(request.prompt)

    try:

        result = await generate_response(
            request.prompt,
            selected_model
        )

        selected_model = result["selected_model"]

        input_tokens = result["input_tokens"]
        output_tokens = result["output_tokens"]

        estimated_cost = calculate_cost(
            selected_model,
            input_tokens,
            output_tokens
        )

        latency = round(
            time.time() - start_time,
            3
        )

        # AI RESPONSE EVALUATION

        evaluation = await evaluate_response(
            request.prompt,
            result["response"]
        )

        evaluation_cost = calculate_cost(
            evaluation.get("evaluation_model", "heuristic"),
            evaluation.get("evaluation_input_tokens", 0),
            evaluation.get("evaluation_output_tokens", 0)
        )

        # SAVE RESPONSE IN CACHE

        save_cached_response(
            request.prompt,
            {
                "response": result["response"],
                "selected_model": selected_model,
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "estimated_cost": estimated_cost
            }
        )

        # SAVE REQUEST AND GET REQUEST ID

        request_id = log_request(
            request.prompt,
            selected_model,
            result["response"],
            input_tokens,
            output_tokens,
            latency,
            estimated_cost,
            "success",
            cache_hit=False
        )

        # LINK EVALUATION TO REQUEST

        save_evaluation(
            request.prompt,
            selected_model,
            evaluation,
            request_id=request_id,
            evaluation_cost=evaluation_cost
        )

    except Exception as error:

        latency = round(
            time.time() - start_time,
            3
        )

        log_request(
            request.prompt,
            selected_model,
            "Request failed",
            0,
            0,
            latency,
            0.0,
            "failed",
            cache_hit=False
        )

        print(
            "Chat request error:",
            str(error)
        )

        raise HTTPException(
            status_code=500,
            detail=(
                "LLM request failed after retries "
                "or processing error."
            )
        )

    return {
        "request_id": request_id,
        "response": result["response"],
        "selected_model": selected_model,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "latency": latency,
        "estimated_cost": estimated_cost,
        "evaluation_cost": evaluation_cost,
        "total_estimated_cost": round(
            estimated_cost + evaluation_cost,
            8
        ),
        "cache_hit": False,
        "evaluation": evaluation,
        "status": "success"
    }


# ==========================================
# LLMOPS STATISTICS
# ==========================================

@app.get("/stats")
def get_stats():

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                COUNT(*) AS total_requests,

                SUM(CASE WHEN status = 'success'
                    THEN 1 ELSE 0 END) AS successful_requests,

                SUM(CASE WHEN status = 'failed'
                    THEN 1 ELSE 0 END) AS failed_requests,

                SUM(CASE WHEN status = 'success'
                    THEN input_tokens ELSE 0 END) AS total_input_tokens,

                SUM(CASE WHEN status = 'success'
                    THEN output_tokens ELSE 0 END) AS total_output_tokens,

                SUM(CASE WHEN status = 'success'
                    THEN estimated_cost ELSE 0 END) AS total_generation_cost,

                SUM(CASE WHEN status = 'success'
                    THEN evaluation_input_tokens ELSE 0 END)
                    AS total_evaluation_input_tokens,

                SUM(CASE WHEN status = 'success'
                    THEN evaluation_output_tokens ELSE 0 END)
                    AS total_evaluation_output_tokens,

                SUM(CASE WHEN status = 'success'
                    THEN evaluation_cost ELSE 0 END)
                    AS total_evaluation_cost,

                AVG(CASE WHEN status = 'success'
                    THEN latency END) AS average_latency

            FROM request_logs
        """)

        result = cursor.fetchone()

    finally:

        connection.close()

    total = result["total_requests"] or 0
    successful = result["successful_requests"] or 0
    failed = result["failed_requests"] or 0

    success_rate = round(
        successful / total * 100,
        2
    ) if total else 0

    failure_rate = round(
        failed / total * 100,
        2
    ) if total else 0

    return {
        "total_requests": total,
        "successful_requests": successful,
        "failed_requests": failed,
        "success_rate": success_rate,
        "failure_rate": failure_rate,
        "success_rate_percent": success_rate,
        "failure_rate_percent": failure_rate,
        "total_input_tokens": result["total_input_tokens"] or 0,
        "total_output_tokens": result["total_output_tokens"] or 0,
        "total_generation_cost_usd": round(
            result["total_generation_cost"] or 0,
            8
        ),
        "total_evaluation_input_tokens": (
            result["total_evaluation_input_tokens"] or 0
        ),
        "total_evaluation_output_tokens": (
            result["total_evaluation_output_tokens"] or 0
        ),
        "total_evaluation_cost_usd": round(
            result["total_evaluation_cost"] or 0,
            8
        ),
        "total_cost_usd": round(
            (result["total_generation_cost"] or 0)
            + (result["total_evaluation_cost"] or 0),
            8
        ),
        "total_tokens": (
            (result["total_input_tokens"] or 0)
            + (result["total_output_tokens"] or 0)
            + (result["total_evaluation_input_tokens"] or 0)
            + (result["total_evaluation_output_tokens"] or 0)
        ),
        "average_latency_seconds": round(
            result["average_latency"] or 0,
            3
        )
    }


# ==========================================
# CACHE PERFORMANCE STATISTICS
# ==========================================

@app.get("/cache-stats")
def get_cache_stats():

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                COUNT(*) AS total_requests,

                SUM(CASE WHEN cache_hit = 1
                    THEN 1 ELSE 0 END) AS cache_hits,

                SUM(CASE WHEN cache_hit = 0
                    THEN 1 ELSE 0 END) AS cache_misses

            FROM request_logs
            WHERE status = 'success'
        """)

        result = cursor.fetchone()

        cursor.execute("""
            SELECT COUNT(*) AS cached_responses
            FROM response_cache
        """)

        cache_result = cursor.fetchone()

    finally:

        connection.close()

    total = result["total_requests"] or 0
    hits = result["cache_hits"] or 0
    misses = result["cache_misses"] or 0

    hit_rate = round(
        hits / total * 100,
        2
    ) if total else 0

    return {
        "total_requests": total,
        "cache_hits": hits,
        "cache_misses": misses,
        "cache_hit_rate": hit_rate,
        "cached_responses": cache_result["cached_responses"] or 0
    }


# ==========================================
# AI EVALUATION STATISTICS
# ==========================================

@app.get("/evaluation-stats")
def get_evaluation_stats():

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                COUNT(*) AS total_evaluations,
                AVG(relevance_score) AS average_relevance,
                AVG(completeness_score) AS average_completeness,
                AVG(quality_score) AS average_quality

            FROM evaluation_logs
        """)

        overall = cursor.fetchone()

        cursor.execute("""
            SELECT
                e.selected_model,
                COUNT(*) AS evaluation_count,
                AVG(e.quality_score) AS average_quality,

                COALESCE(SUM(r.input_tokens), 0)
                    AS total_input_tokens,

                COALESCE(SUM(r.output_tokens), 0)
                    AS total_output_tokens,

                COALESCE(SUM(r.estimated_cost), 0)
                    AS total_generation_cost,

                COALESCE(SUM(r.evaluation_input_tokens), 0)
                    AS total_evaluation_input_tokens,

                COALESCE(SUM(r.evaluation_output_tokens), 0)
                    AS total_evaluation_output_tokens,

                COALESCE(SUM(r.evaluation_cost), 0)
                    AS total_evaluation_cost,

                COALESCE(AVG(r.latency), 0)
                    AS average_latency

            FROM evaluation_logs e

            LEFT JOIN request_logs r
                ON e.request_id = r.id

            GROUP BY e.selected_model
        """)

        model_stats = cursor.fetchall()

    finally:

        connection.close()

    return {
        "total_evaluations": overall["total_evaluations"] or 0,

        "average_relevance": round(
            overall["average_relevance"] or 0,
            2
        ),

        "average_completeness": round(
            overall["average_completeness"] or 0,
            2
        ),

        "average_quality": round(
            overall["average_quality"] or 0,
            2
        ),

        "model_statistics": [
            {
                "model": row["selected_model"],
                "evaluation_count": row["evaluation_count"],

                "average_quality": round(
                    row["average_quality"] or 0,
                    2
                ),

                "total_input_tokens": row["total_input_tokens"],
                "total_output_tokens": row["total_output_tokens"],
                "total_evaluation_input_tokens": (
                    row["total_evaluation_input_tokens"]
                ),
                "total_evaluation_output_tokens": (
                    row["total_evaluation_output_tokens"]
                ),

                "total_generation_cost": round(
                    row["total_generation_cost"],
                    8
                ),
                "total_evaluation_cost": round(
                    row["total_evaluation_cost"],
                    8
                ),
                "total_cost": round(
                    row["total_generation_cost"]
                    + row["total_evaluation_cost"],
                    8
                ),

                "average_latency": round(
                    row["average_latency"],
                    3
                )
            }

            for row in model_stats
        ]
    }


# ==========================================
# REQUEST HISTORY
# ==========================================

@app.get("/request-history")
def get_request_history(limit: int = 100):

    limit = max(
        1,
        min(limit, 500)
    )

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                id,
                user_prompt,
                selected_model,
                input_tokens,
                output_tokens,
                latency,
                estimated_cost,
                evaluation_model,
                evaluation_input_tokens,
                evaluation_output_tokens,
                evaluation_cost,
                status,
                cache_hit,
                created_at

            FROM request_logs

            ORDER BY id DESC

            LIMIT ?
        """, (limit,))

        rows = cursor.fetchall()

        return {
            "total_returned": len(rows),
            "requests": [
                dict(row)
                for row in rows
            ]
        }

    finally:

        connection.close()
