"""Nemo AI agent — self-contained demo agent using Strands + DeepSeek."""

import logging
import os

from sqlalchemy.orm import Session

from nemo.prompt import NEMO_WELCOME, build_nemo_prompt
from nemo.session import nemo_sessions
from nemo.tools import NEMO_TOOLS

logger = logging.getLogger(__name__)


def _create_nemo_agent(system_prompt: str):
    """Create a Strands agent configured for the Nemo demo."""
    from strands import Agent
    from strands.models.openai import OpenAIModel

    client_args: dict = {"api_key": os.getenv("DEEPSEEK_API_KEY")}
    client_args["base_url"] = "https://api.deepseek.com"

    model = OpenAIModel(
        client_args=client_args,
        model_id="deepseek-chat",
        params={"temperature": 0.3},
    )

    return Agent(
        model=model,
        system_prompt=system_prompt,
        tools=NEMO_TOOLS,
    )


def handle_nemo_message(
    db: Session, session_id: str, message: str, visitor_info: dict | None = None,
) -> dict:
    """Process a visitor message and return the Nemo response.

    Returns {"reply": str, "state": str}.
    """
    session = nemo_sessions.get_or_create(session_id)

    # Pre-populate visitor context from returning visitor (browser localStorage)
    if visitor_info and not session["visitor"]["customer_id"]:
        for key in ("name", "phone", "customer_id"):
            if visitor_info.get(key):
                session["visitor"][key] = visitor_info[key]
        logger.info("Nemo session %s: restored visitor %s", session_id[:8], visitor_info.get("name"))

    # Static welcome — no LLM call needed for the greeting
    if session["current_state"] == "GREETING":
        visitor = session["visitor"]
        if visitor["name"]:
            welcome = f"Welcome back, {visitor['name']}! How can I help you today?"
        else:
            welcome = NEMO_WELCOME
        nemo_sessions.append_history(session_id, "user", message)
        nemo_sessions.update_state(session_id, "MAIN_MENU")
        nemo_sessions.append_history(session_id, "assistant", welcome)
        logger.info("Nemo session %s: GREETING -> MAIN_MENU (static welcome)", session_id[:8])
        return {"reply": welcome, "state": "MAIN_MENU"}

    # Append user message to history
    nemo_sessions.append_history(session_id, "user", message)

    # Build visitor context string
    visitor = session["visitor"]
    if visitor["customer_id"]:
        visitor_context = (
            f"Name: {visitor['name']}\n"
            f"Phone: {visitor['phone']}\n"
            f"Customer ID: {visitor['customer_id']}"
        )
    elif visitor["phone"]:
        visitor_context = f"Phone: {visitor['phone']}\n(not yet registered)"
    else:
        visitor_context = "Unknown visitor (not identified yet)"

    # Build system prompt
    system_prompt = build_nemo_prompt(
        visitor_context=visitor_context,
        current_state=session["current_state"],
        history=nemo_sessions.format_history(session_id),
    )

    # Run agent
    try:
        agent = _create_nemo_agent(system_prompt)
        result = agent(f'Visitor message: "{message}"', invocation_state={"db": db, "nemo_session": session})
        response_text = str(result).strip()
    except Exception as e:
        logger.error("Nemo agent error: %s", e, exc_info=True)
        response_text = (
            "I'm sorry, I'm having a little trouble right now. "
            "Could you try again?\nSTATE: " + session["current_state"]
        )

    # Parse state and extract clean message
    new_state = nemo_sessions.parse_state(response_text)
    reply = nemo_sessions.extract_message(response_text)

    if new_state:
        old_state = session["current_state"]
        nemo_sessions.update_state(session_id, new_state)
        if old_state != new_state:
            logger.info("Nemo session %s: %s -> %s", session_id[:8], old_state, new_state)

    # Append assistant reply to history
    nemo_sessions.append_history(session_id, "assistant", reply)

    return {
        "reply": reply,
        "state": new_state or session["current_state"],
    }
