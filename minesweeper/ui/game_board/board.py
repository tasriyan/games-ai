import tkinter as tk
import random
from typing import List, Dict
from business_logic.event_dispatcher import Component, Events, EventDispatcher

class Cell(tk.Button):
    """Board cell that knows its state"""

    def __init__(self, parent, row: int, col: int, colors: Dict, on_left_click, on_right_click):
        super().__init__(parent, width=2, height=1, font=('Segoe UI', 11, 'bold'))

        self.row = row
        self.col = col
        self.value = 0  # 0=empty, -1=mine, 1-8=number
        self.is_revealed = False
        self.is_flagged = False

        # Colors (will be updated by theme events)
        if not colors:
            self.colors = {
                'unrevealed_bg': '#34495E',
                'unrevealed_fg': '#FFFFFF',
                'empty_bg': '#ECF0F1',
                'flag_bg': '#E74C3C',
                'mine_bg': '#C0392B',
                'number_bg': '#FFFFFF',
                'numbers': {1: '#3498DB', 2: '#27AE60', 3: '#E74C3C', 4: '#9B59B6',
                            5: '#F39C12', 6: '#1ABC9C', 7: '#2C3E50', 8: '#E67E22'}
            }
        else:
            self.colors = colors

        self.config(
            bg=self.colors['unrevealed_bg'],
            fg=self.colors['unrevealed_fg'],
            relief=tk.RAISED,
            bd=1,
            activebackground='#5D6D7E'
        )
        self.config(command=lambda: on_left_click(row, col))
        self.bind('<Button-3>', lambda e: on_right_click(row, col))

    def reset(self):
        """Reset cell to initial state"""
        self.value = 0
        self.is_revealed = False
        self.is_flagged = False
        self.config(
            text='',
            state='normal',
            bg=self.colors['unrevealed_bg'],
            fg=self.colors['unrevealed_fg'],
            relief=tk.RAISED
        )

    def reveal(self):
        if self.is_revealed or self.is_flagged:
            return

        self.is_revealed = True

        if self.value == 0:
            # Empty cell
            self.config(
                text='',
                state='disabled',
                bg=self.colors['empty_bg'],
                relief=tk.SUNKEN
            )
        elif self.value == -1:
            # Mine
            self.config(
                text='💣',
                bg=self.colors['mine_bg'],
                relief=tk.SUNKEN
            )
        else:
            # Number
            self.config(
                text=str(self.value),
                bg=self.colors['number_bg'],
                fg=self.colors['numbers'][self.value],
                relief=tk.SUNKEN
            )

    def flag(self):
        """Toggle flag"""
        if self.is_revealed:
            return

        if self.is_flagged:
            self.is_flagged = False
            self.config(
                text='',
                bg=self.colors['unrevealed_bg'],
                relief=tk.RAISED
            )
        else:
            self.is_flagged = True
            self.config(
                text='🚩',
                bg=self.colors['flag_bg'],
                relief=tk.RAISED
            )

    def update_colors(self, colors):
        """Update colors from theme change"""
        self.colors = colors

        # Reapply current state with new colors
        if not self.is_revealed and not self.is_flagged:
            self.config(bg=colors['unrevealed_bg'], fg=colors['unrevealed_fg'])
        elif self.is_flagged:
            self.config(bg=colors['flag_bg'])
        elif self.is_revealed:
            if self.value == 0:
                self.config(bg=colors['empty_bg'])
            elif self.value == -1:
                self.config(bg=colors['mine_bg'])
            else:
                self.config(bg=colors['number_bg'], fg=colors['numbers'][self.value])


class Board(Component):
    """
    Game board that handles all click logic
    Publishes events: first-click, mine-hit, board-completed, flag-planted
    Subscribes to: color-theme-changed, new-game, difficulty-changed
    """

    def __init__(self, parent_frame: tk.Widget, dispatcher: EventDispatcher):
        super().__init__(dispatcher)

        # Create board container with centered alignment
        board_container = tk.Frame(parent_frame, bg='#F5F5F5')
        board_container.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Center the board within its container
        self.frame = tk.Frame(board_container, bg='#FFFFFF', relief=tk.RIDGE, bd=2)
        self.frame.pack(expand=True, padx=10, pady=10)

        # Board state
        self.width = 16
        self.height = 16
        self.mines = 40
        self.cells: List[List[Cell]] = []
        self.first_click_done = False
        self.theme = {}

        # Subscribe to events
        self.subscribe(Events.COLOR_THEME_CHANGED, self._on_theme_changed)
        self.subscribe(Events.NEW_GAME, self._on_new_game)
        self.subscribe(Events.DIFFICULTY_CHANGED, self._on_difficulty_changed)

        self._create_board()

    def _create_board(self):
        # Clear existing
        for widget in self.frame.winfo_children():
            widget.destroy()

        # Create cells
        self.cells = []
        for i in range(self.height):
            row = []
            for j in range(self.width):
                cell = Cell(self.frame, i, j, self.theme, self._on_left_click, self._on_right_click)
                cell.grid(row=i, column=j, padx=1, pady=1)
                row.append(cell)
            self.cells.append(row)

    def _on_left_click(self, row: int, col: int):
        cell = self.cells[row][col]

        if cell.is_flagged or cell.is_revealed:
            return

        # Handle first click
        if not self.first_click_done:
            self._place_mines(row, col)
            self.first_click_done = True
            self.publish(Events.FIRST_CLICK, {'row': row, 'col': col})

        # Check if mine hit
        if cell.value == -1:
            self._reveal_all_mines()
            cell.config(bg='#FF0000')  # Highlight the clicked mine
            self.publish(Events.MINE_HIT, {'row': row, 'col': col})
        else:
            # Safe click - reveal cell(s)
            self._reveal_cell(row, col)

            # Check if board completed
            if self._is_board_complete():
                self.publish(Events.BOARD_COMPLETED)

    def _on_right_click(self, row: int, col: int):
        """Handle right click (flagging)"""
        cell = self.cells[row][col]

        if cell.is_revealed:
            return

        was_flagged = cell.is_flagged
        cell.flag()

        # Publish flag event
        self.publish(Events.FLAG_PLANTED, {
            'row': row,
            'col': col,
            'flagged': cell.is_flagged,
            'unflagged': was_flagged and not cell.is_flagged
        })

    def _place_mines(self, avoid_row: int, avoid_col: int):
        """Place mines randomly, avoiding the first click"""
        mines_placed = 0
        while mines_placed < self.mines:
            row = random.randint(0, self.height - 1)
            col = random.randint(0, self.width - 1)

            # Don't place on first click or if already a mine
            if (row == avoid_row and col == avoid_col) or self.cells[row][col].value == -1:
                continue

            self.cells[row][col].value = -1
            mines_placed += 1

        # Calculate numbers
        for i in range(self.height):
            for j in range(self.width):
                if self.cells[i][j].value != -1:
                    count = 0
                    for di in [-1, 0, 1]:
                        for dj in [-1, 0, 1]:
                            ni, nj = i + di, j + dj
                            if (0 <= ni < self.height and 0 <= nj < self.width and
                                    self.cells[ni][nj].value == -1):
                                count += 1
                    self.cells[i][j].value = count

    def _reveal_cell(self, row: int, col: int):
        """Reveal cell and cascade if empty"""
        if (row < 0 or row >= self.height or col < 0 or col >= self.width):
            return

        cell = self.cells[row][col]
        if cell.is_revealed or cell.is_flagged:
            return

        cell.reveal()

        # Cascade if empty
        if cell.value == 0:
            for di in [-1, 0, 1]:
                for dj in [-1, 0, 1]:
                    self._reveal_cell(row + di, col + dj)

    def _reveal_all_mines(self):
        """Reveal all mines (game over)"""
        for row in self.cells:
            for cell in row:
                if cell.value == -1 and not cell.is_flagged:
                    cell.config(text='💣', bg='#BF616A')
                elif cell.is_flagged and cell.value != -1:
                    cell.config(text='❌', bg='#D08770')

    def _is_board_complete(self) -> bool:
        """Check if all non-mine cells are revealed"""
        for row in self.cells:
            for cell in row:
                if cell.value != -1 and not cell.is_revealed:
                    return False
        return True

    def _on_theme_changed(self, event):
        self.theme = event.data.get('colors', {})
        for row in self.cells:
            for cell in row:
                cell.update_colors(self.theme)

    def _on_new_game(self, event):
        self.first_click_done = False
        for row in self.cells:
            for cell in row:
                cell.reset()

    def _on_difficulty_changed(self, event):
        self.width = event.data['width']
        self.height = event.data['height']
        self.mines = event.data['mines']
        self.first_click_done = False
        self._create_board()

    def get_mine_count(self) -> int:
        """Get remaining mine count for display"""
        flagged_count = sum(1 for row in self.cells for cell in row if cell.is_flagged)
        return self.mines - flagged_count


def add_game_board(root: tk.Tk, dispatcher) -> Board:
    return Board(root, dispatcher)