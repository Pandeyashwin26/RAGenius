"""
Logging utilities for RAGenius
Supports Google Sheets logging for audit trail
"""
import os
from datetime import datetime
from typing import Optional
from src.config import Config


class QuestionLogger:
    """Logs questions and answers to Google Sheets"""
    
    def __init__(self):
        """Initialize logger"""
        self.enabled = Config.ENABLE_LOGGING
        self.sheet = None
        
        if self.enabled:
            try:
                import gspread
                from oauth2client.service_account import ServiceAccountCredentials
                
                # Setup credentials
                scope = [
                    'https://spreadsheets.google.com/feeds',
                    'https://www.googleapis.com/auth/drive'
                ]
                
                creds = ServiceAccountCredentials.from_json_keyfile_name(
                    Config.GOOGLE_SHEETS_CREDENTIALS,
                    scope
                )
                
                client = gspread.authorize(creds)
                self.sheet = client.open_by_key(Config.GOOGLE_SHEET_ID).sheet1
                
                # Initialize headers if needed
                if not self.sheet.row_values(1):
                    self.sheet.append_row([
                        'Timestamp',
                        'Question',
                        'Answer',
                        'Chunks Retrieved',
                        'Session ID'
                    ])
                
            except Exception as e:
                print(f"Warning: Could not initialize Google Sheets logging: {str(e)}")
                self.enabled = False
    
    def log_question(self, question: str, answer: str, num_chunks: int = 0, session_id: str = None) -> bool:
        """
        Log a question and answer
        
        Args:
            question: User question
            answer: Generated answer
            num_chunks: Number of chunks retrieved
            session_id: Optional session identifier
            
        Returns:
            True if logged successfully
        """
        if not self.enabled or not self.sheet:
            return False
        
        try:
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            self.sheet.append_row([
                timestamp,
                question,
                answer,
                num_chunks,
                session_id or ""
            ])
            return True
        except Exception as e:
            print(f"Error logging to Google Sheets: {str(e)}")
            return False
    
    def get_daily_summary(self, date: Optional[str] = None) -> dict:
        """
        Get summary of questions for a specific date
        
        Args:
            date: Date string (YYYY-MM-DD), defaults to today
            
        Returns:
            Dictionary with summary statistics
        """
        if not self.enabled or not self.sheet:
            return {}
        
        if date is None:
            date = datetime.now().strftime("%Y-%m-%d")
        
        try:
            records = self.sheet.get_all_records()
            daily_records = [r for r in records if r.get('Timestamp', '').startswith(date)]
            
            return {
                'date': date,
                'total_questions': len(daily_records),
                'questions': daily_records
            }
        except Exception as e:
            print(f"Error getting daily summary: {str(e)}")
            return {}


class FileLogger:
    """Simple file-based logging alternative"""
    
    def __init__(self, log_file: str = "logs/questions.log"):
        """Initialize file logger"""
        self.log_file = log_file
        os.makedirs(os.path.dirname(log_file), exist_ok=True)
    
    def log_question(self, question: str, answer: str, num_chunks: int = 0) -> bool:
        """Log question and answer to file"""
        try:
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            with open(self.log_file, 'a', encoding='utf-8') as f:
                f.write(f"\n{'='*80}\n")
                f.write(f"Timestamp: {timestamp}\n")
                f.write(f"Question: {question}\n")
                f.write(f"Chunks Retrieved: {num_chunks}\n")
                f.write(f"Answer: {answer}\n")
            return True
        except Exception as e:
            print(f"Error logging to file: {str(e)}")
            return False
