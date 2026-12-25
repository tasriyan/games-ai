"""
Behind --check-ai in the games that use AI. This is apart from launcher.py because PyInstaller packs whatever
a file imports, and the games without AI should not carry the AI libraries.
"""


def check_ai() -> int:
    """Load every AI library the game can use, without calling any of them. For checking a build."""
    from minesweeper.ai.llm.provider_factory import create_llm_provider
    from minesweeper.ai.multi_agents_coordinator import MultiAgentCoordinator  # noqa: F401

    for provider in ("OpenAI", "Anthropic", "Ollama"):
        create_llm_provider(provider, "not-a-key", "no-model").get_llm({})
    print("AI libraries: ok")
    return 0
