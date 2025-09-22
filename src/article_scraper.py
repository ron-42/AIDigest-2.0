import requests
from bs4 import BeautifulSoup
import logging
from typing import Dict, Optional
import time
from urllib.parse import urlparse

logger = logging.getLogger(__name__)

class ArticleScraper:
    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        self.timeout = 10
        
    def scrape_article(self, url: str) -> Optional[Dict]:
        """Scrape article content from URL"""
        try:
            # Handle Google News redirect URLs
            if 'news.google.com' in url:
                url = self._resolve_google_news_url(url)
                if not url:
                    return None
            
            response = requests.get(url, headers=self.headers, timeout=self.timeout, allow_redirects=True)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Extract article content
            content = self._extract_content(soup, url)
            
            return {
                'url': url,
                'content': content,
                'scraped_at': time.time()
            }
            
        except requests.exceptions.Timeout:
            logger.warning(f"Timeout scraping {url}")
            return None
        except requests.exceptions.RequestException as e:
            logger.warning(f"Error scraping {url}: {str(e)}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error scraping {url}: {str(e)}")
            return None
    
    def _resolve_google_news_url(self, google_url: str) -> Optional[str]:
        """Resolve Google News redirect to actual article URL"""
        try:
            # First try to get the redirect
            response = requests.get(google_url, headers=self.headers, timeout=10, allow_redirects=True)
            
            # Parse the response to find the actual article URL
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Google News often has the real URL in a redirect or meta tag
            # Look for common patterns
            canonical = soup.find('link', {'rel': 'canonical'})
            if canonical and canonical.get('href'):
                return canonical['href']
            
            # Check for meta refresh
            meta_refresh = soup.find('meta', {'http-equiv': 'refresh'})
            if meta_refresh:
                content = meta_refresh.get('content', '')
                if 'url=' in content:
                    return content.split('url=')[1].strip()
            
            # If we're still on Google News, we can't get the real article
            if 'news.google.com' in response.url:
                logger.warning(f"Could not resolve Google News URL to actual article")
                return None
                
            return response.url
        except Exception as e:
            logger.warning(f"Error resolving Google News URL: {str(e)}")
            return None
    
    def _extract_content(self, soup: BeautifulSoup, url: str) -> str:
        """Extract main content from article"""
        content_parts = []
        
        # Try to find article content using common selectors
        article_selectors = [
            'article',
            '[role="main"]',
            '.article-content',
            '.article-body',
            '.post-content',
            '.entry-content',
            '.content-body',
            'main',
            '.story-body',
            '.article__body',
            '[itemprop="articleBody"]'
        ]
        
        article_elem = None
        for selector in article_selectors:
            article_elem = soup.select_one(selector)
            if article_elem:
                break
        
        if not article_elem:
            # Fallback to body if no article element found
            article_elem = soup.body
        
        if article_elem:
            # Extract paragraphs
            paragraphs = article_elem.find_all(['p', 'h2', 'h3'])
            for para in paragraphs[:20]:  # Limit to first 20 paragraphs
                text = para.get_text(strip=True)
                if text and len(text) > 30:  # Filter out short snippets
                    content_parts.append(text)
        
        # If still no content, try meta description
        if not content_parts:
            meta_desc = soup.find('meta', attrs={'name': 'description'}) or soup.find('meta', attrs={'property': 'og:description'})
            if meta_desc:
                desc = meta_desc.get('content', '')
                if desc:
                    content_parts.append(desc)
        
        # Join content parts
        content = ' '.join(content_parts)
        
        # Limit content length for LLM processing
        if len(content) > 5000:
            content = content[:5000] + '...'
        
        return content if content else "Unable to extract article content"