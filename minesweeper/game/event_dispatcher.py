from typing import Dict, List, Callable, Any
from dataclasses import dataclass


@dataclass
class Event:
    """Event data structure"""
    type: str
    data: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.data is None:
            self.data = {}


class EventDispatcher:
    """
    Simple pub-sub event dispatcher
    Components can publish events and subscribe to events
    """
    
    def __init__(self):
        self._subscribers: Dict[str, List[Callable]] = {}
    
    def subscribe(self, event_type: str, callback: Callable[[Event], None]):
        """Subscribe to an event type"""
        if event_type not in self._subscribers:
            self._subscribers[event_type] = []
        self._subscribers[event_type].append(callback)
    
    def unsubscribe(self, event_type: str, callback: Callable[[Event], None]):
        """Unsubscribe from an event type"""
        if event_type in self._subscribers:
            if callback in self._subscribers[event_type]:
                self._subscribers[event_type].remove(callback)
    
    def publish(self, event_type: str, data: Dict[str, Any] = None):
        """Publish an event"""
        event = Event(event_type, data)
        
        if event_type in self._subscribers:
            for callback in self._subscribers[event_type]:
                try:
                    callback(event)
                except Exception as e:
                    print(f"Error in event handler for {event_type}: {e}")
    
    def get_subscribers_count(self, event_type: str) -> int:
        """Get number of subscribers for an event type (debugging)"""
        return len(self._subscribers.get(event_type, []))
    
    def list_event_types(self) -> List[str]:
        """List all event types with subscribers (debugging)"""
        return list(self._subscribers.keys())


class Events:
    """All event types used in the minesweeper game"""

    # Board events
    FIRST_CLICK = "first-click"
    MINE_HIT = "mine-hit"
    BOARD_COMPLETED = "board-completed"
    CELL_REVEALED = "cell-revealed"
    CELL_FLAGGED = "cell-flagged"
    FLAG_PLANTED = "flag-planted"  # RESTORED - should never have been removed!

    # Game events
    NEW_GAME = "new-game"
    GAME_READY = "game-ready"
    GAME_WON = "game-won"
    GAME_LOST = "game-lost"
    DIFFICULTY_CHANGED = "difficulty-changed"

    # Timer events
    TIMER_UPDATED = "timer-updated"

    # High score events
    CHECK_HIGH_SCORE = "check-high-score"
    NEW_HIGH_SCORE = "new-high-score"

    # AI and chat events
    USER_WROTE_SOMETHING = "user-wrote-something"
    AI_WROTE_SOMETHING = "ai-wrote-something"
    COLOR_THEME_CHANGED = "color-theme-changed"
    NEW_AI_CONFIG = "new_ai_config"
    AI_DISABLED = "ai-disabled"
    AI_ENABLED = "ai-enabled"

    # Celebration events
    SHOW_CELEBRATION = "show-celebration"

    # Hotel screen events
    GAME_MOMENT = "game-moment"      # something worth a remark happened on the board
    MOOD_CHANGED = "mood-changed"    # the companion read a mood in the chat

    @classmethod
    def all_events(cls):
        """Return all event types"""
        return [
            getattr(cls, attr) for attr in dir(cls)
            if not attr.startswith('_') and isinstance(getattr(cls, attr), str)
        ]

# Component base class
class Component:
    """Base class for all components that use events"""
    
    def __init__(self, dispatcher: EventDispatcher):
        self.dispatcher = dispatcher
    
    def publish(self, event_type: str, data: Dict[str, Any] = None):
        """Publish an event"""
        self.dispatcher.publish(event_type, data)
    
    def subscribe(self, event_type: str, callback: Callable[[Event], None]):
        """Subscribe to an event"""
        self.dispatcher.subscribe(event_type, callback)

    def unsubscribe(self, event_type: str, callback: Callable[[Event], None]):
        self.dispatcher.unsubscribe(event_type, callback)