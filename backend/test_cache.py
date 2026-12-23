
import sqlite3

import cache


def setup_test_cache(tmp_path, monkeypatch):

    test_database = str(tmp_path / "test_cache.db")

    monkeypatch.setattr(
        cache,
        "DATABASE_NAME",
        test_database
    )

    cache.create_cache_table()

    return test_database


def test_cache_miss(tmp_path, monkeypatch):

    setup_test_cache(tmp_path, monkeypatch)

    result = cache.get_cached_response(
        "Explain artificial intelligence"
    )

    assert result is None


def test_cache_hit(tmp_path, monkeypatch):

    setup_test_cache(tmp_path, monkeypatch)

    prompt = "Explain machine learning"

    response = {
        "response": "Machine learning allows computers to learn from data.",
        "selected_model": "openai/gpt-oss-20b",
        "input_tokens": 20,
        "output_tokens": 30,
        "estimated_cost": 0.00001
    }

    cache.save_cached_response(prompt, response)

    result = cache.get_cached_response(prompt)

    assert result is not None
    assert result["response"] == response["response"]
    assert result["selected_model"] == response["selected_model"]


def test_cache_prompt_normalization(tmp_path, monkeypatch):

    setup_test_cache(tmp_path, monkeypatch)

    prompt = "Explain Python"

    response = {
        "response": "Python is a programming language.",
        "selected_model": "openai/gpt-oss-20b",
        "input_tokens": 10,
        "output_tokens": 20,
        "estimated_cost": 0.00001
    }

    cache.save_cached_response(prompt, response)

    result = cache.get_cached_response(
        "  EXPLAIN PYTHON  "
    )

    assert result is not None
    assert result["response"] == response["response"]


def test_expired_cache_entry(tmp_path, monkeypatch):

    test_database = setup_test_cache(
        tmp_path,
        monkeypatch
    )

    prompt = "Explain cloud computing"

    response = {
        "response": "Cloud computing provides computing services over the internet.",
        "selected_model": "openai/gpt-oss-20b",
        "input_tokens": 15,
        "output_tokens": 25,
        "estimated_cost": 0.00001
    }

    cache.save_cached_response(prompt, response)

    connection = sqlite3.connect(test_database)

    connection.execute("""
        UPDATE response_cache
        SET created_at = datetime('now', '-2 days')
    """)

    connection.commit()
    connection.close()

    result = cache.get_cached_response(prompt)

    assert result is None
