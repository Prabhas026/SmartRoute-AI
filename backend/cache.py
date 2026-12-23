
import sqlite3
import hashlib
import os

DATABASE_NAME = os.getenv("DATABASE_NAME", "smartroute.db")

# Cache expiration time: 24 hours
CACHE_TTL_HOURS = 24


def get_cache_connection():

    connection = sqlite3.connect(DATABASE_NAME)
    connection.row_factory = sqlite3.Row

    return connection


# ==========================================
# CREATE CACHE TABLE
# ==========================================

def create_cache_table():

    connection = get_cache_connection()

    try:

        cursor = connection.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS response_cache (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                prompt_hash TEXT UNIQUE NOT NULL,
                prompt TEXT NOT NULL,
                response TEXT NOT NULL,
                selected_model TEXT,
                input_tokens INTEGER DEFAULT 0,
                output_tokens INTEGER DEFAULT 0,
                estimated_cost REAL DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Index for faster cache lookup
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_response_cache_prompt_hash
            ON response_cache(prompt_hash)
        """)

        connection.commit()

    finally:

        connection.close()


# ==========================================
# GENERATE PROMPT HASH
# ==========================================

def generate_prompt_hash(prompt):

    normalized_prompt = prompt.strip().lower()

    return hashlib.sha256(
        normalized_prompt.encode("utf-8")
    ).hexdigest()


# ==========================================
# DELETE EXPIRED CACHE ENTRIES
# ==========================================

def delete_expired_cache():

    connection = get_cache_connection()

    try:

        cursor = connection.cursor()

        cursor.execute("""
            DELETE FROM response_cache
            WHERE created_at <= datetime(
                'now',
                ?
            )
        """, (f"-{CACHE_TTL_HOURS} hours",))

        deleted_count = cursor.rowcount

        connection.commit()

        return deleted_count

    finally:

        connection.close()


# ==========================================
# GET CACHED RESPONSE
# ==========================================

def get_cached_response(prompt):

    # Remove expired entries before checking cache
    delete_expired_cache()

    prompt_hash = generate_prompt_hash(prompt)

    connection = get_cache_connection()

    try:

        cursor = connection.cursor()

        cursor.execute("""
            SELECT *
            FROM response_cache
            WHERE prompt_hash = ?
            AND created_at > datetime(
                'now',
                ?
            )
        """, (
            prompt_hash,
            f"-{CACHE_TTL_HOURS} hours"
        ))

        result = cursor.fetchone()

        if result:
            return dict(result)

        return None

    finally:

        connection.close()


# ==========================================
# SAVE CACHED RESPONSE
# ==========================================

def save_cached_response(prompt, result):

    prompt_hash = generate_prompt_hash(prompt)

    connection = get_cache_connection()

    try:

        cursor = connection.cursor()

        cursor.execute("""
            INSERT OR REPLACE INTO response_cache (
                prompt_hash,
                prompt,
                response,
                selected_model,
                input_tokens,
                output_tokens,
                estimated_cost,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        """, (
            prompt_hash,
            prompt,
            result["response"],
            result["selected_model"],
            result["input_tokens"],
            result["output_tokens"],
            result["estimated_cost"]
        ))

        connection.commit()

    finally:

        connection.close()
