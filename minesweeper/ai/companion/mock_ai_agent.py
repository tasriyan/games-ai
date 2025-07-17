import random
import time
import threading
from minesweeper.game.event_dispatcher import Component, Events, EventDispatcher


class MockAIAgent(Component):
    """
    Simple AI that detects mood and changes companion
    Publishes: color-theme-changed, ai-wrote-something
    Subscribes to: user-wrote-something, game-won, game-lost
    """
    
    def __init__(self, dispatcher: EventDispatcher):
        super().__init__(dispatcher)
        
        # Mood detection keywords
        self.mood_keywords = {
            'happy': ['happy', 'excited', 'great', 'awesome', 'wonderful', 'joy', 'amazing'],
            'sad': ['sad', 'down', 'upset', 'crying', 'depressed', 'blue'],
            'stressed': ['stressed', 'anxious', 'worried', 'overwhelmed', 'pressure'],
            'peaceful': ['calm', 'relaxed', 'peaceful', 'serene', 'zen', 'tranquil'],
            'angry': ['angry', 'mad', 'furious', 'annoyed', 'frustrated'],
            'bored': ['bored', 'boring', 'dull', 'exciting', 'fun', 'energetic']
        }
        
        # Color companion
        self.themes = {
            'neutral': {
                'unrevealed_bg': '#4682B4', 'unrevealed_fg': '#F0F8FF',
                'empty_bg': '#E6E6FA', 'flag_bg': '#6495ED', 'mine_bg': '#4169E1',
                'number_bg': '#F8F8FF',
                'numbers': {1: '#0000CD', 2: '#0000FF', 3: '#4169E1', 4: '#6495ED',
                           5: '#4682B4', 6: '#5F9EA0', 7: '#708090', 8: '#2F4F4F'}
            },
            'happy': {
                'unrevealed_bg': '#87CEEB', 'unrevealed_fg': '#000080',
                'empty_bg': '#98FB98', 'flag_bg': '#FF6347', 'mine_bg': '#FF4500',
                'number_bg': '#FFFACD',
                'numbers': {1: '#FF1493', 2: '#32CD32', 3: '#FF4500', 4: '#8A2BE2',
                           5: '#FF8C00', 6: '#00CED1', 7: '#DC143C', 8: '#B22222'}
            },
            'peaceful': {
                'unrevealed_bg': '#E6E6FA', 'unrevealed_fg': '#483D8B',
                'empty_bg': '#F0FFFF', 'flag_bg': '#DDA0DD', 'mine_bg': '#D8BFD8',
                'number_bg': '#F5F5DC',
                'numbers': {1: '#6495ED', 2: '#9370DB', 3: '#20B2AA', 4: '#87CEEB',
                           5: '#DDA0DD', 6: '#B0C4DE', 7: '#778899', 8: '#696969'}
            },
            'sad': {
                'unrevealed_bg': '#D2B48C', 'unrevealed_fg': '#654321',
                'empty_bg': '#FFEFD5', 'flag_bg': '#CD853F', 'mine_bg': '#A0522D',
                'number_bg': '#FFF8DC',
                'numbers': {1: '#B8860B', 2: '#DAA520', 3: '#CD853F', 4: '#D2691E',
                           5: '#A0522D', 6: '#8B4513', 7: '#654321', 8: '#556B2F'}
            },
            'stressed': {
                'unrevealed_bg': '#F4A460', 'unrevealed_fg': '#2F4F4F',
                'empty_bg': '#FFEFD5', 'flag_bg': '#D2691E', 'mine_bg': '#CD853F',
                'number_bg': '#FAF0E6',
                'numbers': {1: '#D2691E', 2: '#CD853F', 3: '#BC8F8F', 4: '#F4A460',
                           5: '#DEB887', 6: '#D2B48C', 7: '#BC8F8F', 8: '#8B7355'}
            },
            'bored': {
                'unrevealed_bg': '#9932CC', 'unrevealed_fg': '#FFFF00',
                'empty_bg': '#00FF7F', 'flag_bg': '#FF6347', 'mine_bg': '#FF0000',
                'number_bg': '#00FFFF',
                'numbers': {1: '#FF4500', 2: '#32CD32', 3: '#FF1493', 4: '#8A2BE2',
                           5: '#FF8C00', 6: '#00CED1', 7: '#DC143C', 8: '#B22222'}
            }
        }
        
        # AI responses
        self.responses = {
            'mood_change': {
                'happy': "That's wonderful! 🌟 I'm switching to bright, cheerful colors!",
                'sad': "I'm sorry you're feeling down. 💙 Here are some gentle colors.",
                'stressed': "Let me help you relax with some peaceful colors. 😌",
                'peaceful': "Perfect! 🧘‍♀️ Time for some calming colors.",
                'angry': "Take a deep breath. 😤 I'll use some soothing colors.",
                'bored': "Let's jazz things up! 🎉 Time for exciting colors!"
            },
            'game_won': [
                "🎉 Amazing! You're getting really good at this!",
                "🏆 Fantastic work! That was impressive!",
                "⭐ Excellent! You make it look so easy!"
            ],
            'game_lost': [
                "💥 Ouch! That was a tricky one. Try again!",
                "🎯 So close! The mines are sneaky today.",
                "💪 No worries, you'll get it next time!"
            ],
            'general': [
                "How are you feeling today? I can change the colors to match your mood!",
                "Tell me about your mood and I'll adjust the theme accordingly! 😊",
                "I'm here to chat and create the perfect gaming atmosphere for you!",
                "Ready for another game? How's your energy level?"
            ]
        }
        
        # State
        self.current_mood = 'neutral'
        self.conversation_count = 0
        
        # Subscribe to events
        self.subscribe(Events.USER_WROTE_SOMETHING, self._on_user_message)
        self.subscribe(Events.GAME_WON, self._on_game_won)
        self.subscribe(Events.GAME_LOST, self._on_game_lost)
    
    def _on_user_message(self, event):
        """Handle user message in background thread"""
        message = event.data.get('message', '')
        
        # Process in background to avoid blocking UI
        threading.Thread(
            target=self._process_message,
            args=(message,),
            daemon=True
        ).start()
    
    def _process_message(self, message: str):
        """Process user message and respond"""
        # Simulate AI thinking time
        time.sleep(random.uniform(1, 2))
        
        self.conversation_count += 1
        
        # Detect mood
        detected_mood = self._detect_mood(message.lower())
        
        # Generate response
        response = self._generate_response(message, detected_mood)
        
        # Change theme if mood detected
        if detected_mood and detected_mood != self.current_mood:
            self._change_theme(detected_mood)
            self.current_mood = detected_mood
        
        # Send AI response
        self.publish(Events.AI_WROTE_SOMETHING, {'message': response})
    
    def _detect_mood(self, message: str) -> str:
        """Detect mood from user message"""
        for mood, keywords in self.mood_keywords.items():
            if any(keyword in message for keyword in keywords):
                return mood
        return None
    
    def _generate_response(self, message: str, detected_mood: str) -> str:
        """Generate AI response"""
        # First conversation
        if self.conversation_count == 1:
            return "Hi there! Great to meet you! How are you feeling today? 😊"
        
        # Mood change response
        if detected_mood:
            return self.responses['mood_change'].get(detected_mood, 
                f"I can sense you're feeling {detected_mood}. Let me adjust the colors!")
        
        # General response
        return random.choice(self.responses['general'])
    
    def _change_theme(self, mood: str):
        """Change the color theme"""
        if mood in self.themes:
            colors = self.themes[mood]
            self.publish(Events.COLOR_THEME_CHANGED, {'colors': colors, 'mood': mood})
    
    def _on_game_won(self, event):
        """Handle game won"""
        response = random.choice(self.responses['game_won'])
        
        # Maybe switch to happy theme on wins
        if random.random() < 0.3:  # 30% chance
            self._change_theme('happy')
            self.current_mood = 'happy'
            response += " I'm so excited I switched to happy colors! 🌟"
        
        self.publish(Events.AI_WROTE_SOMETHING, {'message': response})
    
    def _on_game_lost(self, event):
        """Handle game lost"""
        response = random.choice(self.responses['game_lost'])
        self.publish(Events.AI_WROTE_SOMETHING, {'message': response})