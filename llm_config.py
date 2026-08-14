"""
LLM configuration: Groq-hosted Llama model via LangChain's ChatGroq integration.

All agents import `get_llm()` from this module so the model/config is centralized.
"""

import os
from langchain_groq import ChatGroq

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL_NAME = os.getenv("GROQ_MODEL_NAME", "llama-3.3-70b-versatile")
LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.3"))


def get_llm() -> ChatGroq:
    """
    Return a configured ChatGroq LLM instance.

    Requires GROQ_API_KEY to be set in the environment.
    """
    if not GROQ_API_KEY:
        raise RuntimeError(
            "GROQ_API_KEY is not set. Add it to your .env file to enable AI features."
        )

    return ChatGroq(
        api_key=GROQ_API_KEY,
        model=GROQ_MODEL_NAME,
        temperature=LLM_TEMPERATURE,
    )
