"""
n8n integration utilities for RAGenius
Supports webhook notifications and document processing triggers
"""
import requests
from typing import Dict, Optional
from src.config import Config


def send_webhook_notification(event_type: str, data: Dict) -> bool:
    """
    Send notification to n8n webhook
    
    Args:
        event_type: Type of event (e.g., 'document_processed', 'question_asked')
        data: Event data to send
        
    Returns:
        True if successful
    """
    if not Config.N8N_WEBHOOK_URL:
        return False
    
    try:
        payload = {
            'event': event_type,
            'timestamp': data.get('timestamp'),
            'data': data
        }
        
        response = requests.post(
            Config.N8N_WEBHOOK_URL,
            json=payload,
            timeout=10
        )
        
        return response.status_code == 200
    except Exception as e:
        print(f"Error sending webhook notification: {str(e)}")
        return False


def notify_document_processed(filename: str, num_chunks: int) -> bool:
    """Notify that a document was processed"""
    from datetime import datetime
    
    return send_webhook_notification(
        'document_processed',
        {
            'filename': filename,
            'num_chunks': num_chunks,
            'timestamp': datetime.now().isoformat()
        }
    )


def notify_question_answered(question: str, answer: str, num_chunks: int) -> bool:
    """Notify that a question was answered"""
    from datetime import datetime
    
    return send_webhook_notification(
        'question_answered',
        {
            'question': question,
            'answer': answer,
            'num_chunks': num_chunks,
            'timestamp': datetime.now().isoformat()
        }
    )
