def select_model(prompt: str):
    word_count = len(prompt.split())

    complex_keywords = [
        "analyze",
        "architecture",
        "research",
        "compare",
        "evaluate",
        "design",
        "debug",
        "explain in detail",
        "step by step"
    ]

    prompt_lower = prompt.lower()

    is_complex = (
        word_count > 100
        or any(keyword in prompt_lower for keyword in complex_keywords)
    )

    if is_complex:
        return "openai/gpt-oss-120b"

    return "openai/gpt-oss-20b"