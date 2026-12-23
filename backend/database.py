
import sqlite3
import os

DATABASE_NAME = os.getenv("DATABASE_NAME", "smartroute.db")


def get_connection():

    connection = sqlite3.connect(DATABASE_NAME)
    connection.row_factory = sqlite3.Row

    return connection


# ==========================================
# CREATE DATABASE TABLES
# ==========================================

def create_tables():

    connection = get_connection()

    try:

        cursor = connection.cursor()

        # ======================================
        # REQUEST MONITORING TABLE
        # ======================================

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS request_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_prompt TEXT NOT NULL,
                selected_model TEXT,
                response TEXT,
                input_tokens INTEGER DEFAULT 0,
                output_tokens INTEGER DEFAULT 0,
                latency REAL,
                estimated_cost REAL,
                status TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                cache_hit INTEGER DEFAULT 0,
                evaluation_model TEXT,
                evaluation_input_tokens INTEGER DEFAULT 0,
                evaluation_output_tokens INTEGER DEFAULT 0,
                evaluation_cost REAL DEFAULT 0
            )
        """)

        # Check existing request_logs columns
        cursor.execute("PRAGMA table_info(request_logs)")

        request_columns = [
            column["name"]
            for column in cursor.fetchall()
        ]

        # Add missing columns safely
        new_request_columns = {
            "cache_hit": "INTEGER DEFAULT 0",
            "evaluation_model": "TEXT",
            "evaluation_input_tokens": "INTEGER DEFAULT 0",
            "evaluation_output_tokens": "INTEGER DEFAULT 0",
            "evaluation_cost": "REAL DEFAULT 0"
        }

        for column_name, column_type in new_request_columns.items():

            if column_name not in request_columns:

                cursor.execute(
                    f"""
                    ALTER TABLE request_logs
                    ADD COLUMN {column_name} {column_type}
                    """
                )

        # ======================================
        # RESPONSE EVALUATION TABLE
        # ======================================

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS evaluation_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                request_id INTEGER,
                user_prompt TEXT NOT NULL,
                selected_model TEXT,
                relevance_score REAL,
                completeness_score REAL,
                quality_score REAL,
                evaluation_method TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Check existing evaluation_logs columns
        cursor.execute("PRAGMA table_info(evaluation_logs)")

        evaluation_columns = [
            column["name"]
            for column in cursor.fetchall()
        ]

        if "request_id" not in evaluation_columns:

            cursor.execute("""
                ALTER TABLE evaluation_logs
                ADD COLUMN request_id INTEGER
            """)

        # ======================================
        # DATABASE INDEX
        # ======================================

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_evaluation_request_id
            ON evaluation_logs(request_id)
        """)

        connection.commit()

    finally:

        connection.close()


# ==========================================
# SAVE EVALUATION AND TOKEN USAGE
# ==========================================

def save_evaluation(
    prompt,
    model,
    evaluation,
    request_id=None,
    evaluation_cost=0.0
):

    connection = get_connection()

    try:

        cursor = connection.cursor()

        # Save evaluation scores
        cursor.execute("""
            INSERT INTO evaluation_logs (
                request_id,
                user_prompt,
                selected_model,
                relevance_score,
                completeness_score,
                quality_score,
                evaluation_method
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            request_id,
            prompt,
            model,
            evaluation["relevance_score"],
            evaluation["completeness_score"],
            evaluation["quality_score"],
            evaluation["evaluation_method"]
        ))

        evaluation_id = cursor.lastrowid

        # Update evaluator usage in request_logs
        if request_id is not None:

            cursor.execute("""
                UPDATE request_logs
                SET
                    evaluation_model = ?,
                    evaluation_input_tokens = ?,
                    evaluation_output_tokens = ?,
                    evaluation_cost = ?
                WHERE id = ?
            """, (
                evaluation.get("evaluation_model", "heuristic"),
                evaluation.get("evaluation_input_tokens", 0),
                evaluation.get("evaluation_output_tokens", 0),
                evaluation_cost,
                request_id
            ))

        connection.commit()

        return evaluation_id

    finally:

        connection.close()
