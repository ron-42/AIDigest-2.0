import requests
import json
import logging
from typing import Dict
from datetime import datetime

logger = logging.getLogger(__name__)

class TeamsPublisher:
    def __init__(self, endpoint_url: str):
        self.endpoint_url = endpoint_url
        
    def publish_to_teams(self, content: Dict) -> bool:
        try:
            # Get the plain text version for the message
            plain_text = content.get('plain_text', '')
            markdown = content.get('markdown', '')
            article_count = content.get('article_count', 0)
            
            # Create subject line
            subject = f"🤖 AI News Digest - {datetime.now().strftime('%B %d, %Y')} ({article_count} articles)"
            
            # Format markdown for Teams compatibility
            message = self._format_for_teams(markdown) if markdown else plain_text
            
            # Prepare the request body according to the schema
            request_body = {
                "subject": subject,
                "message": message
            }
            
            headers = {
                'Content-Type': 'application/json'
            }
            
            logger.info(f"Sending digest to Power Automate endpoint")
            
            response = requests.post(
                self.endpoint_url,
                headers=headers,
                data=json.dumps(request_body),
                timeout=30
            )
            
            if response.status_code in [200, 202]:
                logger.info("Successfully posted to Power Automate/Teams")
                return True
            else:
                logger.error(f"Failed to post to Power Automate. Status: {response.status_code}, Response: {response.text}")
                return False
                
        except requests.exceptions.Timeout:
            logger.error("Timeout while posting to Power Automate")
            return False
        except requests.exceptions.RequestException as e:
            logger.error(f"Error posting to Power Automate: {str(e)}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error posting to Power Automate: {str(e)}")
            return False
    
    def test_connection(self) -> bool:
        try:
            test_body = {
                "subject": "🔧 AI Digest Bot - Connection Test",
                "message": "Connection successful! The bot is ready to send AI news digests.\n\nThis is a test message from the AI Digest pipeline."
            }
            
            response = requests.post(
                self.endpoint_url,
                headers={'Content-Type': 'application/json'},
                data=json.dumps(test_body),
                timeout=10
            )
            
            if response.status_code in [200, 202]:
                logger.info("Power Automate endpoint connection test successful")
                return True
            else:
                logger.error(f"Power Automate endpoint test failed: {response.status_code}")
                return False
                
        except Exception as e:
            logger.error(f"Power Automate endpoint test error: {str(e)}")
            return False
    
    def _format_for_teams(self, markdown: str) -> str:
        """Format markdown specifically for Microsoft Teams compatibility"""
        # Teams specific formatting adjustments
        formatted = markdown
        
        # Ensure proper line breaks for Teams
        # Teams needs double line breaks for proper spacing
        formatted = formatted.replace('\n-', '\n\n-')  # Add space before bullet points
        formatted = formatted.replace('\n*', '\n\n*')  # Add space before italics if used as bullets
        
        # Ensure headers have proper spacing
        formatted = formatted.replace('\n##', '\n\n##')
        formatted = formatted.replace('\n###', '\n\n###')
        
        # Clean up any triple line breaks
        while '\n\n\n' in formatted:
            formatted = formatted.replace('\n\n\n', '\n\n')
        
        return formatted