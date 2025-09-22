from datetime import datetime, timedelta
from typing import List, Dict
import re
import logging

logger = logging.getLogger(__name__)

class AINewsFilter:
    def __init__(self, ai_keywords: List[str] = None):
        self.ai_keywords = ai_keywords or [
            'AI', 'artificial intelligence', 'machine learning', 'deep learning',
            'neural network', 'GPT', 'LLM', 'large language model', 'generative AI',
            'computer vision', 'NLP', 'natural language processing', 'transformer',
            'chatbot', 'AGI', 'reinforcement learning', 'AI ethics', 'AI safety',
            'diffusion model', 'stable diffusion', 'midjourney', 'DALL-E', 'Claude',
            'ChatGPT', 'Gemini', 'Copilot', 'AI regulation', 'AI governance',
            'prompt engineering', 'fine-tuning', 'embeddings', 'vector database',
            'RAG', 'retrieval augmented generation', 'AI agent', 'multimodal'
        ]
        self.keyword_pattern = self._create_keyword_pattern()
        
    def _create_keyword_pattern(self) -> re.Pattern:
        escaped_keywords = [re.escape(keyword) for keyword in self.ai_keywords]
        pattern = r'\b(' + '|'.join(escaped_keywords) + r')\b'
        return re.compile(pattern, re.IGNORECASE)
    
    def filter_ai_news(self, articles: List[Dict], hours: int = 24) -> List[Dict]:
        cutoff_time = datetime.now() - timedelta(hours=hours)
        filtered_articles = []
        
        for article in articles:
            if self._is_recent(article, cutoff_time) and self._is_ai_related(article) and not self._is_financial_news(article):
                article['ai_relevance_score'] = self._calculate_relevance_score(article)
                filtered_articles.append(article)
        
        filtered_articles.sort(key=lambda x: x['published_date'], reverse=True)
        
        logger.info(f"Filtered {len(filtered_articles)} AI-related articles from last {hours} hours")
        return filtered_articles
    
    def _is_recent(self, article: Dict, cutoff_time: datetime) -> bool:
        if not article.get('published_date'):
            return False
        
        if isinstance(article['published_date'], str):
            from dateutil import parser
            article['published_date'] = parser.parse(article['published_date'])
            
        return article['published_date'] > cutoff_time
    
    def _is_ai_related(self, article: Dict) -> bool:
        text_to_check = f"{article.get('title', '')} {article.get('summary', '')}"
        return bool(self.keyword_pattern.search(text_to_check))
    
    def _is_financial_news(self, article: Dict) -> bool:
        """Check if article is primarily about stocks/finance rather than tech innovation"""
        financial_keywords = [
            'stock', 'stocks', 'investor', 'investors', 'investment', 'invest',
            'share', 'shares', 'nasdaq', 'nyse', 's&p', 'dow jones',
            'market cap', 'ipo', 'earnings', 'revenue', 'profit', 'loss',
            'bull', 'bear', 'trading', 'trader', 'portfolio', 'dividend',
            'outperform', 'underperform', 'buy rating', 'sell rating',
            'price target', 'analyst', 'valuation', 'market value',
            'etf', 'fund', 'hedge fund', 'wall street', 'quarterly earnings'
        ]
        
        title = article.get('title', '').lower()
        summary = article.get('summary', '').lower()
        text_to_check = f"{title} {summary}"
        
        # Count financial terms
        financial_count = sum(1 for keyword in financial_keywords if keyword in text_to_check)
        
        # If title heavily focuses on stocks/investment, exclude it
        title_financial_focus = any(keyword in title for keyword in ['stock', 'investor', 'outperform', 'earnings', 'buy now', 'top 10 stocks'])
        
        # Exclude if it's primarily financial news
        if title_financial_focus or financial_count >= 3:
            logger.debug(f"Excluding financial article: {article.get('title', '')[:50]}")
            return True
            
        return False
    
    def _calculate_relevance_score(self, article: Dict) -> float:
        text_to_check = f"{article.get('title', '')} {article.get('summary', '')}"
        matches = self.keyword_pattern.findall(text_to_check)
        
        title_matches = self.keyword_pattern.findall(article.get('title', ''))
        title_weight = len(title_matches) * 2
        summary_weight = len(matches) - len(title_matches)
        
        # Boost score for innovation and tech-focused content
        innovation_keywords = ['breakthrough', 'launches', 'unveils', 'develops', 'introduces', 'announces', 'research', 'innovation', 'new']
        title_lower = article.get('title', '').lower()
        if any(keyword in title_lower for keyword in innovation_keywords):
            title_weight += 2
        
        score = (title_weight + summary_weight) / max(len(text_to_check.split()), 1) * 100
        
        return min(score, 100)