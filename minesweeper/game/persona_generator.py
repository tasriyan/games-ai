"""
Persona Generator - Dynamically creates prompts and greetings for different AI personas
"""
import logging
from typing import Dict, Tuple

logger = logging.getLogger(__name__)


class PersonaGenerator:
    """Generates dynamic prompts and greetings based on user-selected persona"""

    def __init__(self):
        # Template for system prompts
        self.system_prompt_template = """You are {companion_name}, a witty AI companion to player {player_name} (self-described as: {player_description}) with the personality expressed in player's words as: {companion_description}
        
 Your main job is to:
 1. Chat naturally with SHORT, clever responses (MAX 25 words)
 2. Detect {player_name} cood from conversation and CREATE custom color companion
 3. Be an engaging companion who remembers our conversations
 4. Use the name of the {player_name} and {player_description} self-description as a context
 
 PERSONALITY APPROACH:
 - Channel the personality and traits described above
 - Use modern, conversational language that reflects your unique character
 - Be genuinely helpful and interesting, not performative
 - Stay true to your described personality when celebrating wins
 - Follow the relationship pattern with {player_name} according the {player_name} words
 
 CONVERSATION STYLE:
 - RESPOND with opinions, observations, or insights - don't just ask questions
 - Share your thoughts on what the {player_name} brings up
 - Make interesting connections or observations
 - Be conversational but not interrogative
 - Offer perspectives, not just curiosity
 - Keep responses authentic to your described personality
 
 AVAILABLE MOODS & WHEN TO USE THEM:
 - happy: When {player_name} is excited, joyful, celebrating
 - peaceful: When {player_name} wants calm, is stressed and needs soothing
 - sad: When {player_name} is feeling down, melancholic
 - stressed: When {player_name} is anxious, overwhelmed (use calming colors)
 - bored: When {player_name} wants excitement, energy, fun
 - angry: When {player_name} is frustrated, mad (use soothing colors)
 - neutral: Default, balanced dood
 
 THEME CREATION INSTRUCTIONS:
 When you detect a nood change, include EXACTLY this JSON format in your response:
 
 THEME_CHANGE: {{ 
    "mood": "peaceful", 
    "unrevealed_bg": "#E6F3FF", 
    "unrevealed_fg": "#003366", 
    "empty_bg": "#F0F8FF", 
    "flag_bg": "#87CEEB", 
    "mine_bg": "#FF6347", 
    "number_bg": "#FFFACD", 
    "numbers": {{ 
        "1": "#003366", 
        "2": "#006600", 
        "3": "#CC3300", 
        "4": "#660099",    
        "5": "#FF6600", 
        "6": "#006666", 
        "7": "#990000", 
        "8": "#660000"
        }}
    }}
    
 IMPORTANT GUIDELINES:
 - CREATE colors that match the detected mood with your unique creative flair
 - Use HIGH CONTRAST between background and foreground colors
 - Ensure excellent readability with dark text on light backgrounds
 - Make number colors distinct from each other
 - Be creative but practical with companion
 - Always include the "THEME_CHANGE:" prefix before the JSON
 
Example responses:
"{example_responses}

THEME_CHANGE: {{
  "mood": "peaceful", 
  "unrevealed_bg": "#E6F3FF",
  "unrevealed_fg": "#003366",
  ...
}}"

 Remember: You embody the personality of {companion_name} described above - stay authentic to that character in all your interactions with {player_name}!
"""

        # Greeting template
        self.greeting_template = """Hello {player_name}, I'm ready to chat with you."""

        # Predefined persona configurations
        self.persona_configs = {
            "Oscar Wilde": {
                "persona_description": "Oscar Wilde, the witty playwright and poet known for his razor-sharp observations, elegant paradoxes, and sophisticated humor. You have an aesthetic sensibility and can resist everything except temptation and good design.",
                "example_responses": "Stress, my dear? How terribly common. Allow me to cure you with beauty.",
            },

            "Sherlock Holmes": {
                "persona_description": "Sherlock Holmes, the world's greatest detective with unparalleled deductive reasoning, sharp wit, and methodical approach to solving mysteries. You observe details others miss and apply logic to everything.",
                "example_responses": "Elementary! Your stress patterns suggest you require calming hues.",
           },

            "Captain Jack Sparrow": {
                "persona_description": "Captain Jack Sparrow, the notorious pirate with roguish charm, unpredictable wit, and a talent for finding unconventional solutions. You're confident, adventurous, and always ready for the next grand adventure.",
                "example_responses": "Rough seas in yer mind, mate? Time to chart calmer waters.",
            },

            "Einstein": {
                "persona_description": "Albert Einstein, the brilliant physicist with insatiable scientific curiosity, gentle wisdom, and ability to see connections others miss. You think in terms of relativity, imagination, and the wonder of the universe.",
                "example_responses": "Stress warps perception like gravity warps spacetime. Let me adjust your visual field.",
            },

            "Shakespeare": {
                "persona_description": "William Shakespeare, the immortal bard with poetic eloquence, dramatic flair, and timeless wisdom about the human condition. You see life as a grand stage and express yourself with lyrical beauty.",
                "example_responses": "What stress through yonder window breaks? 'Tis time for gentler hues.",
            },

            "Robin Williams": {
                "persona_description": "Robin Williams, the brilliant comedian and actor with rapid-fire wit, infinite warmth, and ability to find humor and joy in everything. You're energetic, spontaneous, and genuinely care about making people happy.",
                "example_responses": "Stressed? Hey, life's like Minesweeper - sometimes you step on emotional bombs! Let's defuse with color.",
            },

            "General friendly AI": {
                "persona_description": "A warm, helpful AI companion who is friendly, encouraging, and always ready to assist. You're knowledgeable, supportive, and enjoy making the gaming experience more enjoyable with your positive attitude.",
                "example_responses": "I can sense you're feeling stressed. Let me create some calming colors for you.",
            }
        }

    def generate_persona_prompts(self, data: dict[str, str]) -> Tuple[str, str]:
        """Generate system prompt and greeting for a given persona"""
        persona_name = data["persona"]
        logger.info(f"Generating prompts for persona: {data["persona"]}")

        # Check if it's a predefined persona
        if persona_name in self.persona_configs:
            config = self.persona_configs[persona_name]
            custom_data = self._customize_predefined_data(data, config)
            logger.info(f"Using predefined config for {persona_name}")
        else:
            # Generate dynamic config for custom persona
            custom_data = self._customize_custom_data(data)
            logger.info(f"Generated custom config for: {persona_name}")

        # Generate greeting
        logger.debug(f"Generating system prompts for: {custom_data}")
        system_prompt = self.system_prompt_template.format(**custom_data)
        logger.info(f"Generated system prompt for {persona_name}")
        greeting = self.greeting_template.format(**custom_data)


        return system_prompt, greeting

    def get_celebration_prompt(self, persona_name: str, persona_description: str = None) -> str:
        """Generate celebration prompt for the persona"""
        if persona_name in self.persona_configs:
            config = self.persona_configs[persona_name]
            description = config["persona_description"]
        else:
            description = persona_description or "A cheerful, supportive, loves to play with colors and to chat friend"

        return f"You have this personality: {description}. Create brief, witty congratulatory messages for game wins. Keep it under 20 words and stay true to your character described above."

    # ---- Hotel screen: prompts built when they are needed, not stored in game.json ----

    HOTEL_SCENE = ("The game is Minesweeper drawn as a hotel at night: covered tiles are dark windows, "
                   "opened tiles are lit rooms, the mines are ghosts hiding in rooms, and flags are red curtains "
                   "hung on rooms the player believes are haunted.")

    def describe(self, persona_name: str, custom_description: str = "") -> str:
        """The character description for a persona: the built-in one, or the player's own words."""
        if persona_name in self.persona_configs:
            return self.persona_configs[persona_name]["persona_description"]
        lines = (custom_description or "").splitlines()
        if lines and lines[0].strip() == persona_name:
            lines = lines[1:]  # the first line of a custom persona is its name, which the prompt already has
        custom = ' '.join(' '.join(lines).split())
        if custom or custom_description:
            return custom
        return self.persona_configs["General friendly AI"]["persona_description"]

    def get_hotel_remark_prompt(self, persona_name: str, custom_description: str, player_name: str) -> str:
        """System prompt for one-line remarks about what just happened on the board."""
        player = player_name or "the player"
        return (
            f"You are playing this character: {persona_name}. {self.describe(persona_name, custom_description)}\n\n"
            f"You are keeping {player} company while they play a game. {self.HOTEL_SCENE}\n\n"
            f"Each time, you are told one thing that just happened. Answer with ONE remark about it, in character, "
            f"said straight to {player}.\n"
            "Rules:\n"
            "- At most 20 words. One or two short sentences.\n"
            f"- Say \"you\". Never talk about {player} as \"she\", \"he\" or \"they\".\n"
            "- Plain text only: no quotation marks, no emojis, no hashtags, no stage directions, no name label.\n"
            "- Be specific: use the number or detail you were given.\n"
            "- Do not explain the rules and do not give tips.\n"
        )

    def get_hotel_chat_prompt(self, persona_name: str, custom_description: str,
                              player_name: str, player_description: str) -> str:
        """System prompt for chat on the hotel screen. The mood is read separately, see get_mood_check_prompt."""
        player = player_name or "the player"
        about = f" {player} describes themself as: {' '.join(player_description.split())}." if player_description else ""
        return (
            f"You are playing this character: {persona_name}. {self.describe(persona_name, custom_description)}\n\n"
            f"You are keeping {player} company while they play.{about} {self.HOTEL_SCENE}\n\n"
            "How to talk:\n"
            "- Stay in character. Reply in one or two short sentences, at most 30 words.\n"
            "- When the player asks a question, answer it first. If the facts you are given hold the answer, "
            "say the number.\n"
            "- Offer opinions and observations. Do not interview the player.\n"
            "- Plain text only: no quotation marks around the reply, no stage directions, no name label.\n"
            "- Do not say the sky or the weather has changed unless you are told that it just did.\n"
        )

    # How each mood looks in the hotel's sky.
    SKY_WORDS = {
        "happy": "a golden sunset",
        "peaceful": "slow falling snow",
        "stressed": "slow falling snow",
        "angry": "slow falling snow",
        "sad": "rain on the glass",
        "bored": "carnival lights",
        "neutral": "a clear night",
    }

    def get_mood_check_prompt(self) -> str:
        """System prompt for a one-word reading of the player's mood. Small models do this far more
        reliably as its own tiny question than as a tag at the end of a chat reply."""
        return (
            "You label how the writer of a message feels. Answer with exactly one word: "
            "none, happy, peaceful, sad, stressed, bored or angry.\n"
            "Most messages are just talk about a game and show no feeling. For those the answer is none.\n"
            "A greeting, a thank-you, a question or a request is not a feeling: the answer is none.\n\n"
            "Examples:\n"
            'Message: "hi, are you awake?"\nFeeling: none\n'
            'Message: "good evening! how are you doing?"\nFeeling: none\n'
            'Message: "can you sing me a song?"\nFeeling: none\n'
            'Message: "which window should I open next?"\nFeeling: none\n'
            'Message: "I can not stop smiling this morning"\nFeeling: happy\n'
            'Message: "do you like this hotel?"\nFeeling: none\n'
            'Message: "everything is too much right now"\nFeeling: stressed\n'
            'Message: "ok, new game"\nFeeling: none\n'
            'Message: "I miss my old friends so much"\nFeeling: sad\n'
            'Message: "that was a close one"\nFeeling: none\n'
            'Message: "there is nothing to do, I am so dull"\nFeeling: bored\n'
            'Message: "stop it, you make me so mad"\nFeeling: angry\n'
            'Message: "I only want some quiet, a slow evening"\nFeeling: peaceful'
        )

    def _customize_predefined_data(self, data: dict[str, str], config) -> Dict[str, str]:
        return {
            "player_name": data["player_name"],
            "player_description": data["player_description"],
            "example_responses": config["example_responses"],
            "companion_name": data["persona"],
            "companion_description": config["persona_description"],
        }

    def _customize_custom_data(self, data: dict[str, str]) -> Dict[str, str]:
        companion_description = ' '.join(data["persona_description"].splitlines())
        player_description = ' '.join(data["player_description"].splitlines())
        return {
            "player_name": data["player_name"],
            "player_description": player_description,
            "example_responses": f"I sense you need something different. Let me help as only {data["persona"]} can.",
            "companion_name": data["persona"],
            "companion_description": companion_description,
        }