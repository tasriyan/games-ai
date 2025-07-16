import json
import os
from datetime import datetime
from typing import Dict, Optional
from dataclasses import dataclass, asdict
import logging

logger = logging.getLogger(__name__)

@dataclass
class HighScore:
    """Single high score record"""
    time_seconds: int
    difficulty: str  # "Easy (9x9, 10)", "Medium (16x16, 40)", etc.
    timestamp: str
    player_name: str = "Player"
    
    def to_dict(self) -> dict:
        return asdict(self)


class HallOfFame:
    """
    Simple hall of fame storage - using json files for now
    Tracks best time for each difficulty level
    """
    
    def __init__(self, filename: str = "hall_of_fame.json"):
        self.filename = filename
        self.records: Dict[str, HighScore] = {}
        self.load_records()
    
    def load_records(self):
        """Load records from file"""
        try:
            if os.path.exists(self.filename):
                with open(self.filename, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                # Convert back to HighScore objects
                for difficulty, record_data in data.items():
                    self.records[difficulty] = HighScore(**record_data)
                
                logger.info(f"Loaded {len(self.records)} hall of fame records")
            else:
                logger.info("No existing hall of fame file found")
                
        except Exception as e:
            logger.error(f"Error loading hall of fame: {e}")
            self.records = {}
    
    def save_records(self):
        """Save records to file"""
        try:
            # Convert to serializable dict
            data = {}
            for difficulty, record in self.records.items():
                data[difficulty] = record.to_dict()
            
            with open(self.filename, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Saved {len(self.records)} hall of fame records")
            
        except Exception as e:
            logger.error(f"Error saving hall of fame: {e}")
    
    def check_and_record(self, time_seconds: int, difficulty: str, player_name: str = "Player") -> tuple[bool, Optional[HighScore]]:
        """
        Check if time is a new record and record it if so
        Returns: (is_new_record, previous_record_or_none)
        """
        logger.info(f"Checking time {time_seconds}s for difficulty '{difficulty}'")
        
        previous_record = self.records.get(difficulty)
        is_new_record = False
        
        if previous_record is None:
            # First record for this difficulty
            is_new_record = True
            logger.info(f"First record for {difficulty}")
        elif time_seconds < previous_record.time_seconds:
            # New record!
            is_new_record = True
            logger.info(f"New record! {time_seconds}s beats previous {previous_record.time_seconds}s")
        else:
            logger.info(f"No record. Current: {time_seconds}s, Best: {previous_record.time_seconds}s")
        
        if is_new_record:
            # Create new record
            new_record = HighScore(
                time_seconds=time_seconds,
                difficulty=difficulty,
                timestamp=datetime.now().isoformat(),
                player_name=player_name
            )
            
            self.records[difficulty] = new_record
            self.save_records()
            
            return True, previous_record
        
        return False, previous_record
    
    def get_best_time(self, difficulty: str) -> Optional[HighScore]:
        """Get best time for a difficulty"""
        return self.records.get(difficulty)
    
    def get_all_records(self) -> Dict[str, HighScore]:
        """Get all records"""
        return self.records.copy()
    
    def get_records_summary(self) -> str:
        """Get a summary string of all records"""
        if not self.records:
            return "No records yet!"
        
        summary = "🏆 Hall of Fame:\n"
        for difficulty, record in self.records.items():
            mins = record.time_seconds // 60
            secs = record.time_seconds % 60
            time_str = f"{mins:02d}:{secs:02d}"
            summary += f"  {difficulty}: {time_str} ({record.player_name})\n"
        
        return summary.strip()