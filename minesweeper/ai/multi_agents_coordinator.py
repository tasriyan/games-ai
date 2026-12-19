import logging
import threading

from typing import Dict, Any, Literal
from typing_extensions import TypedDict

from langgraph.graph import StateGraph, END

from minesweeper.ai.llm.base_provider import BaseProvider, DefaultProvider
from minesweeper.ai.llm.provider_factory import create_llm_provider
from minesweeper.ai.companion.companion_agent import CreativeAgent
from minesweeper.ai.companion.reply_cleanup import clean_reply, extract_mood
from minesweeper.ai.companion.theme_change_response import extract_theme_change, remove_theme_change_pattern
from minesweeper.ai.scores.scores_agent import ScoresTrackingAgent
from minesweeper.game.event_dispatcher import Component, Events, EventDispatcher
from minesweeper.game.game_config_manager import GameConfigManager
from minesweeper.game.game_scores_manager import GameScoresManager

logger = logging.getLogger(__name__)

class AgentState(TypedDict):
    """State shared between agents"""
    user_message: str
    agent_response: str
    needs_tools: bool
    game_data: Dict[str, Any]
    celebration_data: Dict[str, Any]
    theme_change: Dict[str, Any]
    # Used by the hotel screen
    user_context: str             # one line about the game, sent along with a chat message
    game_moment: Dict[str, Any]   # something that just happened on the board
    request_id: str               # lets the screen match an answer to what it asked
    mood: str                     # the mood the companion read in the chat, if any
    error: str                    # why there is no answer, when the model could not be reached

class MultiAgentCoordinator(Component):
    """
    LangGraph-based coordinator that manages Creative and Tools agents
    """
    
    def __init__(self,
                 dispatcher: EventDispatcher,
                 llm_provider: BaseProvider,
                 game_mgr: GameConfigManager,
                 scores_mgr: GameScoresManager,
                 style: str = "classic"):
        logger.info("=== INITIALIZING LANGGRAPH MULTI-AGENT COORDINATOR ===")
        super().__init__(dispatcher)

        self._llm_provider = llm_provider
        self._game_mgr = game_mgr
        self._scores_mgr = scores_mgr
        # "classic" is the Tk window. "hotel" is the web screen: it also remarks on game moments,
        # and it records best times itself, so a win never waits on the scores agent there.
        self._style = style
        self._active = False
        # Remarks are asked for one at a time, and only the newest is worth asking for.
        self._moment_lock = threading.Lock()
        self._latest_moment = ''

        self._setup()

        self.subscribe(Events.NEW_AI_CONFIG, self._on_new_config)
        self.subscribe(Events.AI_DISABLED, self._on_ai_disabled)
        self.subscribe(Events.AI_ENABLED, self._on_ai_enabled)
        
        logger.info("LangGraph Multi-Agent Coordinator initialization complete")

    def set_as_active(self):
        self._on_ai_enabled(None)

    def _setup(self):

        if isinstance(self._llm_provider, DefaultProvider):
            return

        # Initialize agents
        self.creative_agent = CreativeAgent(self._llm_provider, self._game_mgr, self._style)
        self.scores_agent = ScoresTrackingAgent(self._llm_provider, self._scores_mgr)

        # Setup LangGraph workflow
        self._setup_workflow()
    
    def _setup_workflow(self):
        """Setup the LangGraph workflow"""
        logger.info("Setting up LangGraph workflow...")
        
        # Create workflow graph
        workflow = StateGraph(AgentState)
        
        # Add nodes
        workflow.add_node("creative", self._creative_node)
        workflow.add_node("scores", self._scores_node)
        workflow.add_node("finalize", self._finalize_node)
        
        # Define routing logic
        workflow.add_conditional_edges(
            "creative",
            self._route_after_creative,
            {
                "scores": "scores",
                "finalize": "finalize"
            }
        )
        
        workflow.add_edge("scores", "finalize")
        workflow.add_edge("finalize", END)
        
        # Set entry point
        workflow.set_entry_point("creative")
        
        # Compile the graph
        self.app = workflow.compile()
        
        logger.info("LangGraph workflow setup complete")
    
    def _creative_node(self, state: AgentState) -> AgentState:
        """Creative agent node - handles mood and companion"""
        logger.info("🎨 CREATIVE NODE: Processing message")
        
        try:
            if state.get("user_message"):
                # Regular chat message
                response = self.creative_agent.process_user_message(
                    state["user_message"], state.get("user_context", ""))
            elif state.get("game_moment"):
                # Something happened on the board (hotel screen)
                response = self.creative_agent.process_game_moment(state["game_moment"])
            elif state.get("game_data"):
                # Game won message
                game_data = state["game_data"]
                response = self.creative_agent.process_game_won(
                    game_data["time_seconds"], 
                    game_data["difficulty"]
                )
            else:
                response = "Hello! How are you feeling today?"
            
            # Extract theme changes
            theme_change = extract_theme_change(response)
            
            # Update state
            state["agent_response"] = response
            state["theme_change"] = theme_change
            if self._style == "hotel" and state.get("user_message"):
                state["mood"] = self.creative_agent.detected_mood or extract_mood(response) or ""
            else:
                state["mood"] = extract_mood(response) or ""
            state["error"] = "" if response else self.creative_agent.last_error
            
            # Determine if we need tools (only for game completion)
            state["needs_tools"] = bool(state.get("game_data"))
            
            logger.info(f"Creative node complete. Needs tools: {state['needs_tools']}")
            return state
            
        except Exception as e:
            logger.error(f"Error in creative node: {e}")
            if self._style == "hotel":
                state["agent_response"] = ""
                state["error"] = str(e)
            else:
                state["agent_response"] = "I'm having trouble thinking right now. Let's keep playing! 😊"
            state["needs_tools"] = False
            return state
    
    def _scores_node(self, state: AgentState) -> AgentState:
        """Tools agent node - handles high scores"""
        logger.info("🔧 TOOLS NODE: Checking high scores")
        
        try:
            game_data = state.get("game_data", {})
            
            if game_data:
                result = self.scores_agent.check_high_score(
                    game_data["time_seconds"],
                    game_data["difficulty"]
                )

                if result["is_new_record"]:
                    state["celebration_data"] = result["celebration_data"]
                    logger.info(f"New record detected: {result['message']}")
                else:
                    logger.info(f"No new record: {result['message']}")
            
            logger.info("Tools node complete")
            return state
            
        except Exception as e:
            logger.error(f"Error in tools node: {e}")
            return state
    
    def _finalize_node(self, state: AgentState) -> AgentState:
        """Finalize and emit events"""
        logger.info("✅ FINALIZE NODE: Emitting events")
        
        try:
            if self._style == "hotel":
                return self._finalize_for_hotel(state)

            # Clean response (remove THEME_CHANGE pattern)
            clean_response = remove_theme_change_pattern(state["agent_response"])
            
            # Emit AI response
            self.publish(Events.AI_WROTE_SOMETHING, {'message': clean_response})
            
            # Emit theme change if present
            if state.get("theme_change"):
                self.publish(Events.COLOR_THEME_CHANGED, {
                    'colors': state["theme_change"],
                    'mood': state["theme_change"].get("mood", "neutral")
                })
            
            # Emit celebration if present
            if state.get("celebration_data"):
                self.publish(Events.SHOW_CELEBRATION, state["celebration_data"])
            
            logger.info("Events emitted successfully")
            return state
            
        except Exception as e:
            logger.error(f"Error in finalize node: {e}")
            return state

    def _finalize_for_hotel(self, state: AgentState) -> AgentState:
        """Hotel screen: send the words, say what they answer, and pass on the mood as one word."""
        is_remark = bool(state.get("game_moment"))
        message = clean_reply(state.get("agent_response", ""),
                              speaker=self._game_mgr.get_persona(),
                              max_chars=220 if is_remark else 400)

        self.publish(Events.AI_WROTE_SOMETHING, {
            'message': message,
            'kind': 'remark' if is_remark else 'chat',
            'request_id': state.get("request_id", ""),
            'error': state.get("error", "") if not message else ""
        })

        if state.get("mood") and not is_remark:
            self.publish(Events.MOOD_CHANGED, {'mood': state["mood"]})

        return state

    def _route_after_creative(self, state: AgentState) -> Literal["scores", "finalize"]:
        """Route after creative agent based on whether tools are needed"""
        if state.get("needs_tools", False):
            logger.info("🔀 ROUTING: Going to scores agent for tools")
            return "scores"
        else:
            logger.info("🔀 ROUTING: Going directly to finalize")
            return "finalize"
    
    def _on_user_message(self, event):
        """Handle user message"""
        message = event.data.get('message', '')
        logger.info(f"📥 USER MESSAGE EVENT RECEIVED: '{message}'")
        
        # Process in background thread
        thread = threading.Thread(
            target=self._process_user_workflow,
            args=(message, event.data.get('context', ''), event.data.get('request_id', '')),
            daemon=True
        )
        thread.start()
    
    def _process_user_workflow(self, message: str, context: str = "", request_id: str = ""):
        """Process user message through workflow"""
        logger.info(f"🔄 PROCESSING USER WORKFLOW: '{message}'")
        
        try:
            initial_state = {
                "user_message": message,
                "user_context": context,
                "request_id": request_id,
                "agent_response": "",
                "needs_tools": False,
                "game_data": {},
                "celebration_data": {},
                "theme_change": {}
            }
            
            # Run the workflow
            final_state = self.app.invoke(initial_state)
            logger.info("✅ User workflow completed successfully")
            
        except Exception as e:
            logger.error(f"💥 ERROR in user workflow: {e}")
            # Fallback
            if self._style == "hotel":
                self.publish(Events.AI_WROTE_SOMETHING, {
                    'message': '', 'kind': 'chat', 'request_id': request_id, 'error': str(e)
                })
                return
            self.publish(Events.AI_WROTE_SOMETHING, {
                'message': "Sorry, I'm having trouble thinking right now. Let's keep playing! 😊"
            })

    def _on_game_moment(self, event):
        """Hotel screen: something happened on the board that deserves a remark"""
        moment = event.data or {}
        logger.info(f"🏨 GAME MOMENT EVENT RECEIVED: {moment.get('beat')}")
        self._latest_moment = moment.get('request_id', '')

        thread = threading.Thread(
            target=self._process_moment_workflow,
            args=(moment,),
            daemon=True
        )
        thread.start()

    def _process_moment_workflow(self, moment: dict):
        """Run one game moment through the workflow: creative agent, then finalize"""
        request_id = moment.get('request_id', '')
        with self._moment_lock:
            if request_id != self._latest_moment:
                # A newer moment arrived while this one waited its turn. Nobody is listening for
                # this answer any more, so do not make the model (and the newer moment) wait for it.
                logger.info(f"Skipping the remark on {moment.get('beat')}: a newer moment has overtaken it")
                return
            try:
                initial_state = {
                    "user_message": "",
                    "game_moment": moment,
                    "request_id": request_id,
                    "agent_response": "",
                    "needs_tools": False,
                    "game_data": {},
                    "celebration_data": {},
                    "theme_change": {}
                }
                self.app.invoke(initial_state)

            except Exception as e:
                logger.error(f"💥 ERROR in game moment workflow: {e}")
                self.publish(Events.AI_WROTE_SOMETHING, {
                    'message': '', 'kind': 'remark', 'request_id': request_id, 'error': str(e)
                })
    
    def _on_game_won(self, event):
        """Handle game won event"""
        game_data = event.data or {}
        logger.info(f"🏆 GAME WON EVENT RECEIVED: {game_data}")
        
        # Process in background thread
        thread = threading.Thread(
            target=self._process_game_workflow,
            args=(game_data,),
            daemon=True
        )
        thread.start()

    def _on_ai_enabled(self, event):
        if self._active:
            return  # already listening; subscribing twice would answer everything twice
        self._active = True
        logger.info("Subscribing to events...")
        self.subscribe(Events.USER_WROTE_SOMETHING, self._on_user_message)
        if self._style == "hotel":
            self.subscribe(Events.GAME_MOMENT, self._on_game_moment)
        else:
            self.subscribe(Events.GAME_WON, self._on_game_won)

    def _on_ai_disabled(self, event):
        self._active = False
        logger.info("Unsubscribing from events...")
        self.unsubscribe(Events.USER_WROTE_SOMETHING, self._on_user_message)
        self.unsubscribe(Events.GAME_WON, self._on_game_won)
        self.unsubscribe(Events.GAME_MOMENT, self._on_game_moment)

    def _on_new_config(self, event):
        """Handle AI settings change event"""
        self._llm_provider = create_llm_provider(
                        provider = event.data.get('provider_name'),
                        api_key=event.data.get('api_key'),
                        model=event.data.get('model'))
        self._setup()
    
    def _process_game_workflow(self, game_data: dict):
        """Process game won through workflow"""
        logger.info(f"🔄 PROCESSING GAME WORKFLOW: {game_data}")
        
        try:
            initial_state = {
                "user_message": "",
                "agent_response": "",
                "needs_tools": True,  # Always need tools for game completion
                "game_data": game_data,
                "celebration_data": {},
                "theme_change": {}
            }
            
            # Run the workflow
            final_state = self.app.invoke(initial_state)
            logger.info("✅ Game workflow completed successfully")
            
        except Exception as e:
            logger.error(f"💥 ERROR in game workflow: {e}")
            # Fallback
            self.publish(Events.AI_WROTE_SOMETHING, {
                'message': "🎉 Great job! That was awesome! 🎉"
            })
