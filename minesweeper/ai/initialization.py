import logging
from tkinter import messagebox

from minesweeper.ai.llm.provider_factory import create_llm_provider_safe
from minesweeper.ai.multi_agents_coordinator import MultiAgentCoordinator
from minesweeper.game.game_scores_manager import GameScoresManager
from minesweeper.game.game_config_manager import GameConfigManager

logger = logging.getLogger(__name__)

def initialize_ai(dispatcher, game_mgr: GameConfigManager, scores_mgr: GameScoresManager):
    try:
        coordinator = _initialize_coordinator(dispatcher, game_mgr, scores_mgr)

        if game_mgr.get_ai_state() == "enabled":
            if coordinator:
                coordinator.set_as_active()
            logger.info("AI is enabled, showing ai mode message")
        else:
            logger.info("AI is disabled, showing classic mode message")
    except Exception as e:
        player_name = game_mgr.get_player()[0]
        logger.error(f"Failed to initialize AI companion for player {player_name}: {e}", exc_info=True)

        messagebox.showwarning(
            "AI Unavailable - Switching to Classic Mode",
            f"Sorry {player_name}, the AI companion couldn't be initialized.\n\n"
            f"Error: {str(e)}\n\n"
            f"The game will continue in classic mode. You can try enabling "
            f"AI again through Settings → Game Settings.\n\n"
            f"Enjoy your game! 🎯"
        )

        return

def _initialize_coordinator(dispatcher, game_mgr, scores_mgr) -> MultiAgentCoordinator | None:
    try:
        provider = game_mgr.get_llm_provider()
        api_key = game_mgr.get_api_key()
        model = game_mgr.get_model()
        coordinator = _create_multi_agent_coordinator(dispatcher,
                                                        provider=provider,
                                                        game_mgr=game_mgr,
                                                        scores_mgr=scores_mgr,
                                                        model=model,
                                                        api_key=api_key)
        return coordinator
    except Exception as e:
        player_name = game_mgr.get_player()[0]
        logger.error(f"Failed to initialize AI companion for player {player_name}: {e}", exc_info=True)

        return None

def _create_multi_agent_coordinator(dispatcher,
                                    provider,
                                    game_mgr,
                                    scores_mgr,
                                    model,
                                    api_key) -> MultiAgentCoordinator:
    """Create multi-agent coordinator with error handling"""
    logger.info("🏭 CREATING MULTI-AGENT COORDINATOR")
    try:
        provider = create_llm_provider_safe(provider=provider, model=model, api_key=api_key)
        coordinator = MultiAgentCoordinator(dispatcher, provider, game_mgr, scores_mgr)
        logger.info("✅ MULTI-AGENT COORDINATOR CREATED SUCCESSFULLY")
        return coordinator
    except Exception as e:
        logger.error(f"💥 FAILED TO CREATE MULTI-AGENT COORDINATOR: {e}")
        print(f"Failed to create multi-agent coordinator: {e}")
        print("Make sure you have LangGraph and valid api key!")
        raise