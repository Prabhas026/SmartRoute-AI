
from router import select_model


def test_simple_prompt_uses_20b():

    prompt = "Hi"

    model = select_model(prompt)

    assert model == "openai/gpt-oss-20b"


def test_complex_prompt_uses_120b():

    prompt = (
        "Explain the architecture of an intelligent "
        "LLM gateway step by step."
    )

    model = select_model(prompt)

    assert model == "openai/gpt-oss-120b"


def test_long_prompt_uses_120b():

    prompt = "Explain machine learning " * 110

    model = select_model(prompt)

    assert model == "openai/gpt-oss-120b"


def test_research_prompt_uses_120b():

    prompt = "Conduct research on artificial intelligence."

    model = select_model(prompt)

    assert model == "openai/gpt-oss-120b"
