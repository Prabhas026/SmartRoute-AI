
import pytest
from unittest.mock import AsyncMock, patch
from fastapi import HTTPException

import main


@pytest.mark.asyncio
async def test_failure():

    with patch(
        "main.get_cached_response",
        return_value=None
    ):

        with patch(
            "main.generate_response",
            new_callable=AsyncMock,
            side_effect=Exception("Simulated failure")
        ):

            with pytest.raises(HTTPException) as exc_info:

                await main.chat(
                    main.ChatRequest(
                        prompt="This is a simulated failure test"
                    )
                )

    assert exc_info.value.status_code == 500

    assert (
        exc_info.value.detail
        == "LLM request failed after retries or processing error."
    )
