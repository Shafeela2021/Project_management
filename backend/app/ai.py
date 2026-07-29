import json
import os
from typing import Any

import httpx
from fastapi import HTTPException

MODEL = "gpt-5.6-terra"
OPENAI_URL = "https://api.openai.com/v1/chat/completions"


def validate_board(board: Any) -> dict[str, Any]:
    if not isinstance(board, dict) or not isinstance(board.get("columns"), list) or not isinstance(board.get("cards"), dict):
        raise ValueError("Board must contain columns and cards")

    cards = board["cards"]
    seen_cards: set[str] = set()
    for column in board["columns"]:
        if not isinstance(column, dict) or not all(isinstance(column.get(key), str) for key in ("id", "title")):
            raise ValueError("Each column must have an id and title")
        if not isinstance(column.get("cardIds"), list):
            raise ValueError("Each column must contain cardIds")
        for card_id in column["cardIds"]:
            if not isinstance(card_id, str) or card_id not in cards or card_id in seen_cards:
                raise ValueError("Each card must appear once in the board")
            seen_cards.add(card_id)

    if seen_cards != set(cards):
        raise ValueError("Every card must belong to a column")
    for card_id, card in cards.items():
        if not isinstance(card, dict) or card.get("id") != card_id or not all(isinstance(card.get(key), str) for key in ("title", "details")):
            raise ValueError("Each card must have id, title, and details")
    return board


async def apply_ai_request(message: str, board: dict[str, Any]) -> dict[str, Any]:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise HTTPException(status_code=503, detail="OPENAI_API_KEY is not configured")

    system_prompt = """You are the assistant for a Kanban board. Answer the user's request and, when requested, update the board. Return JSON only with exactly two keys: response (a concise string) and board (the complete board object). The board has columns [{id, title, cardIds}] and cards keyed by ID with {id, title, details}. Preserve IDs unless creating a card, in which case create a unique card- ID. Every card must occur in exactly one column."""
    payload = {
        "model": MODEL,
        "temperature": 0.2,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": json.dumps({"request": message, "board": board})},
        ],
    }
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(
                OPENAI_URL,
                json=payload,
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            )
            response.raise_for_status()
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail="AI service request failed") from exc

    try:
        content = response.json()["choices"][0]["message"]["content"]
        result = json.loads(content)
        if not isinstance(result.get("response"), str):
            raise ValueError("Missing response")
        result["board"] = validate_board(result.get("board"))
        return {"response": result["response"], "board": result["board"]}
    except (KeyError, TypeError, json.JSONDecodeError, ValueError) as exc:
        raise HTTPException(status_code=502, detail="AI service returned an invalid board update") from exc
