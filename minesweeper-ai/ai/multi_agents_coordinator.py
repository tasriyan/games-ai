import logging
import threading

from typing import Dict, Any, Literal
from typing_extensions import TypedDict

from langgraph.graph import StateGraph, END

from ai.llm.base_provider import BaseProvider, DefaultProvider
from ai.llm.provider_factory import create_llm_provider, create_llm_provider_safe
from ai.themes.creative_agent import CreativeAgent
from ai.themes.theme_change_response import extract_theme_change, remove_theme_change_pattern
from ai.scores.scores_tracking_agent import ScoresTrackingAgent
from business_logic.event_dispatcher import Component, Events, EventDispatcher

logger = logging.getLogger(__name__)

class AgentState(TypedDict):
    """State shared between agents"""
    user_message: str
    agent_response: str
    needs_tools: bool
    game_data: Dict[str, Any]
    celebration_data: Dict[str, Any]
    theme_change: Dict[str, Any]

class MultiAgentCoordinator(Component):
    """
    LangGraph-based coordinator that manages Creative and Tools agents
    """
    
    def __init__(self,
                 dispatcher: EventDispatcher,
                 llm_provider: BaseProvider):
        logger.info("=== INITIALIZING LANGGRAPH MULTI-AGENT COORDINATOR ===")
        super().__init__(dispatcher)

        self._setup(llm_provider)

        self.subscribe(Events.NEW_AI_CONFIG, self._on_new_config)
        self.subscribe(Events.AI_DISABLED, self._on_ai_disabled)
        self.subscribe(Events.AI_ENABLED, self._on_ai_enabled)
        
        logger.info("LangGraph Multi-Agent Coordinator initialization complete")

    def set_as_active(self):
        self._on_ai_enabled(None)

    def _setup(self, llm_provider: BaseProvider):

        if isinstance(llm_provider, DefaultProvider):
            return

        # Initialize agents
        self.creative_agent = CreativeAgent(llm_provider)
        self.scores_agent = ScoresTrackingAgent(llm_provider)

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
        """Creative agent node - handles mood and themes"""
        logger.info("🎨 CREATIVE NODE: Processing message")
        
        try:
            if state.get("user_message"):
                # Regular chat message
                response = self.creative_agent.process_user_message(state["user_message"])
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
            
            # Determine if we need tools (only for game completion)
            state["needs_tools"] = bool(state.get("game_data"))
            
            logger.info(f"Creative node complete. Needs tools: {state['needs_tools']}")
            return state
            
        except Exception as e:
            logger.error(f"Error in creative node: {e}")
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
            args=(message,),
            daemon=True
        )
        thread.start()
    
    def _process_user_workflow(self, message: str):
        """Process user message through workflow"""
        logger.info(f"🔄 PROCESSING USER WORKFLOW: '{message}'")
        
        try:
            initial_state = {
                "user_message": message,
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
            self.publish(Events.AI_WROTE_SOMETHING, {
                'message': "Sorry, I'm having trouble thinking right now. Let's keep playing! 😊"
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
        logger.info("Subscribing to events...")
        self.subscribe(Events.USER_WROTE_SOMETHING, self._on_user_message)
        self.subscribe(Events.GAME_WON, self._on_game_won)

    def _on_ai_disabled(self, event):
        logger.info("Unsubscribing from events...")
        self.unsubscribe(Events.USER_WROTE_SOMETHING, self._on_user_message)
        self.unsubscribe(Events.GAME_WON, self._on_game_won)

    def _on_new_config(self, event):
        """Handle AI settings change event"""
        self._setup(create_llm_provider(
                        provider = event.data.get('provider_name'),
                        api_key=event.data.get('api_key'),
                        model=event.data.get('model')))
    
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
    
    # def get_conversation_summary(self) -> str:
    #     """Get conversation summary from creative agent"""
    #     return self.creative_agent.get_conversation_summary()


# Factory functions
def create_multi_agent_coordinator(dispatcher: EventDispatcher,
                                   provider: str,
                                   model: str,
                                   api_key: str) -> MultiAgentCoordinator:
    """Create multi-agent coordinator with error handling"""
    logger.info("🏭 CREATING MULTI-AGENT COORDINATOR")
    try:
        provider = create_llm_provider_safe(provider=provider, model=model, api_key=api_key)
        coordinator = MultiAgentCoordinator(dispatcher, provider)
        logger.info("✅ MULTI-AGENT COORDINATOR CREATED SUCCESSFULLY")
        return coordinator
    except Exception as e:
        logger.error(f"💥 FAILED TO CREATE MULTI-AGENT COORDINATOR: {e}")
        print(f"Failed to create multi-agent coordinator: {e}")
        print("Make sure you have LangGraph and valid api key!")
        raise
