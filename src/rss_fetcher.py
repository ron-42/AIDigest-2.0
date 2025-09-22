import feedparser
from datetime import datetime
from typing import List, Dict
import logging
from dateutil import parser as date_parser
import time

logger = logging.getLogger(__name__)

class RSSFeedFetcher:
    def __init__(self, feed_urls: List[str]):
        self.feed_urls = feed_urls
        
    def fetch_all_feeds(self) -> List[Dict]:
        all_articles = []
        
        for feed_url in self.feed_urls:
            try:
                logger.info(f"Fetching RSS feed from: {feed_url}")
                feed = feedparser.parse(feed_url)
                
                if feed.bozo:
                    logger.warning(f"Feed parsing issue for {feed_url}: {feed.bozo_exception}")
                
                for entry in feed.entries:
                    article = self._parse_entry(entry, feed_url)
                    if article:
                        all_articles.append(article)
                        
                time.sleep(0.5)
                
            except Exception as e:
                logger.error(f"Error fetching feed {feed_url}: {str(e)}")
                
        logger.info(f"Fetched {len(all_articles)} articles from {len(self.feed_urls)} feeds")
        return all_articles
    
    def _parse_entry(self, entry: Dict, source_url: str) -> Dict:
        try:
            published_date = None
            if hasattr(entry, 'published_parsed') and entry.published_parsed:
                published_date = datetime.fromtimestamp(time.mktime(entry.published_parsed))
            elif hasattr(entry, 'published') and entry.published:
                published_date = date_parser.parse(entry.published)
            elif hasattr(entry, 'updated_parsed') and entry.updated_parsed:
                published_date = datetime.fromtimestamp(time.mktime(entry.updated_parsed))
            elif hasattr(entry, 'updated') and entry.updated:
                published_date = date_parser.parse(entry.updated)
            else:
                published_date = datetime.now()
            
            summary = entry.get('summary', '')
            if not summary and hasattr(entry, 'description'):
                summary = entry.description
            
            return {
                'title': entry.get('title', 'No Title'),
                'link': entry.get('link', ''),
                'summary': summary,
                'published_date': published_date,
                'source': source_url,
                'author': entry.get('author', 'Unknown')
            }
        except Exception as e:
            logger.error(f"Error parsing entry: {str(e)}")
            return None