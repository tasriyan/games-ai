"""Initialize all config managers early in the application lifecycle"""
import logging
import os

from minesweeper.game.game_config_manager import GameConfigManager
from minesweeper.game.game_scores_manager import GameScoresManager
from minesweeper.game.llm_config_manager import LLMConfigManager

logger = logging.getLogger(__name__)

def initialize_managers(main_dir, save_dir=None) -> (LLMConfigManager, GameConfigManager, GameScoresManager):
    """save_dir, when given, is the one folder that holds game.json and scores.json (used for test runs)."""
    if save_dir:
        os.makedirs(save_dir, exist_ok=True)
        return (_initialize_llm_config_manager(main_dir),
                GameConfigManager(os.path.join(save_dir, "game.json")),
                GameScoresManager(os.path.join(save_dir, "scores.json")))
    return _initialize_llm_config_manager(main_dir), _initialize_game_config_manager(main_dir), _initialize_scores_manager(main_dir)

def _initialize_llm_config_manager(main_dir) -> LLMConfigManager:
    # Try multiple possible paths for the LLM config
    possible_paths = [
        os.path.join(main_dir, "setup", "llm.json"),
        os.path.join(main_dir, "llm.json"),
        os.path.join(main_dir, "..", "setup", "llm.json"),
        "setup/llm.json",
        "llm.json"
    ]

    config_path: str = None
    for path in possible_paths:
        if os.path.exists(path):
            config_path = path
            logger.info(f"Found LLM config at: {path}")
            break

    if not config_path:
        raise FileNotFoundError(f"Config file not found: {config_path}")

    return LLMConfigManager(config_path)

def _initialize_game_config_manager(main_dir) -> GameConfigManager:
    # Try multiple possible paths for the LLM config
    possible_paths = [
        os.path.join(main_dir, "save", "llm.json"),
        os.path.join(main_dir, "game.json"),
        os.path.join(main_dir, "..", "save", "game.json"),
        "save/game.json",
        "game.json"
    ]

    config_path: str = None
    for path in possible_paths:
        if os.path.exists(path):
            config_path = path
            logger.info(f"Found game config at: {path}")
            break
    mgr = GameConfigManager(config_path) if config_path else GameConfigManager(os.path.join(main_dir, "save", "game.json"))
    return mgr

def _initialize_scores_manager(main_dir) -> GameScoresManager:
    # Try multiple possible paths for the LLM config
    possible_paths = [
        os.path.join(main_dir, "save", "scores.json"),
        os.path.join(main_dir, "scores.json"),
        os.path.join(main_dir, "..", "save", "scores.json"),
        "save/scores.json",
        "scores.json"
    ]

    config_path: str = None
    for path in possible_paths:
        if os.path.exists(path):
            config_path = path
            logger.info(f"Found scores config at: {path}")
            break

    mgr = GameScoresManager(config_path) if config_path else GameScoresManager(os.path.join(main_dir, "save", "scores.json"))
    return mgr