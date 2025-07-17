import time

from minesweeper.game.event_dispatcher import Component, Events, EventDispatcher

class MinesweeperGame(Component):
    """
    Game manager
    Publishes: game-won, game-lost
    Subscribes to: first-click, mine-hit, board-completed, new-game
    """
    
    def __init__(self, dispatcher: EventDispatcher):
        super().__init__(dispatcher)
        
        # Game state
        self.game_started = False
        self.game_over = False
        self.difficulty = {
            "width": 16, "height": 16, "mines": 40, "name" : "16x16 (40 mines)"
        }

        # Timer state
        self.start_time = None
        self.current_time_seconds = 0
        self.timer_running = False
        
        # Subscribe to board events
        self.subscribe(Events.FIRST_CLICK, self._on_first_click)
        self.subscribe(Events.MINE_HIT, self._on_mine_hit)
        self.subscribe(Events.BOARD_COMPLETED, self._on_board_completed)
        self.subscribe(Events.NEW_GAME, self._on_new_game)
        self.subscribe(Events.DIFFICULTY_CHANGED, self._on_difficulty_changed)

        # Start timer update loop
        self._schedule_timer_update()
    
    def _on_first_click(self, event):
        """Handle first click - game starts"""
        self.game_started = True
        self.game_over = False
        self.start_time = time.time()
        self.timer_running = True
        print(f"🚀 Game started! Timer running...")
    
    def _on_mine_hit(self, event):
        """Handle mine hit - game lost"""
        if not self.game_over:
            self.game_over = True
            self.timer_running = False
            print(f"💥 Game lost in {self.current_time_seconds} seconds")
            self.publish(Events.GAME_LOST)

    def _on_board_completed(self, event):
        """Handle board completed - game won"""
        if not self.game_over:
            self.game_over = True
            self.timer_running = False

            # Emit game won event with time and difficulty data
            game_data = {
                'time_seconds': self.current_time_seconds,
                'difficulty': self.difficulty.get('name', 'Unknown')
            }

            print(f"🏆 Game won in {self.current_time_seconds} seconds on {game_data['difficulty']}")
            self.publish(Events.GAME_WON, game_data)

    def _on_new_game(self, event):
        """Handle new game"""
        self.game_started = False
        self.game_over = False
        self.timer_running = False
        self.start_time = None
        self.current_time_seconds = 0

        self.publish(Events.GAME_READY, {
            "width": self.difficulty["width"],
            "height": self.difficulty["height"],
            "mines": self.difficulty["mines"],
        })
        print(f"🎮 New game ready: {self.difficulty.get('name', 'Unknown')}")

    def _on_difficulty_changed(self, event):
        difficulty_data = event.data
        width = difficulty_data['width']
        height = difficulty_data['height']
        mines = difficulty_data['mines']

        self.difficulty = {
            "width" : width,
            "height" : height,
            "mines" : mines,
            "name" : f"{width}x{height} ({mines} mines)"
        }

    def _schedule_timer_update(self):
        """Schedule timer updates every second"""
        self._update_timer()
        # Schedule next update in 1000ms
        if hasattr(self, 'dispatcher') and self.dispatcher:
            # Use the event system to schedule updates
            import threading
            threading.Timer(1.0, self._schedule_timer_update).start()

    def _update_timer(self):
        """Update the game timer"""
        if self.timer_running and self.start_time:
            self.current_time_seconds = int(time.time() - self.start_time)

            # Emit timer update event
            self.publish(Events.TIMER_UPDATED, {
                'time_seconds': self.current_time_seconds
            })