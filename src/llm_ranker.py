from groq import Groq
from typing import List, Dict
import json
import logging
from datetime import datetime
import re

logger = logging.getLogger(__name__)

class LLMRanker:
    def __init__(self, api_key: str):
        self.client = Groq(api_key=api_key)
        # Using Llama 3.3 70B - latest model available on Groq
        self.model = "llama-3.3-70b-versatile"
        
    def rank_and_select_top_news(self, articles: List[Dict], top_n: int = 10) -> List[Dict]:
        if len(articles) <= top_n:
            logger.info(f"Article count ({len(articles)}) <= {top_n}, returning all articles")
            return articles
        
        try:
            articles_for_ranking = self._prepare_articles_for_ranking(articles[:50])
            
            prompt = self._create_ranking_prompt(articles_for_ranking, top_n)
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system", 
                        "content": "You are an AI news curator expert. Rank news based on: 1) Significance to AI field, 2) Novelty/Breaking nature, 3) Impact on industry/research, 4) Relevance to current AI trends, 5) Source credibility. Always respond with a valid JSON array of indices."
                    },
                    {
                        "role": "user", 
                        "content": prompt
                    }
                ],
                temperature=0.3,
                max_tokens=500,
                top_p=0.9
            )
            
            ranking_result = response.choices[0].message.content
            selected_indices = self._parse_ranking_result(ranking_result)
            
            selected_articles = []
            for idx in selected_indices[:top_n]:
                if 0 <= idx < len(articles):
                    article = articles[idx].copy()
                    article['rank'] = len(selected_articles) + 1
                    article['ranking_reason'] = self._get_ranking_reason(article)
                    selected_articles.append(article)
            
            logger.info(f"Selected top {len(selected_articles)} articles from {len(articles)}")
            return selected_articles
            
        except Exception as e:
            logger.error(f"Error in LLM ranking: {str(e)}")
            logger.info("Falling back to relevance score ranking")
            return self._fallback_ranking(articles, top_n)
    
    def _prepare_articles_for_ranking(self, articles: List[Dict]) -> str:
        prepared = []
        for i, article in enumerate(articles):
            title = article['title'][:100] if article.get('title') else 'No title'
            summary = article.get('summary', '')[:150] if article.get('summary') else 'No summary'
            score = article.get('ai_relevance_score', 0)
            prepared.append(f"{i}. Title: {title}\n   Summary: {summary}\n   Score: {score:.1f}")
        return "\n\n".join(prepared)
    
    def _create_ranking_prompt(self, articles_text: str, top_n: int) -> str:
        return f"""Analyze these AI news articles and select the {top_n} most important ones for a professional organization.

Articles:
{articles_text}

Select the {top_n} most significant articles considering:
- AI/ML innovation and new technology developments
- Research breakthroughs and scientific advances
- Product launches and feature releases from tech companies
- Industry partnerships and collaborations
- AI applications in various sectors (healthcare, education, enterprise)
- Open source AI projects and community developments

AVOID selecting:
- Stock market and investment focused articles
- Financial performance and earnings reports
- Trading and investor recommendations

Focus on TECHNICAL INNOVATION and INDUSTRY IMPACT, not financial aspects.

Return ONLY a JSON array of indices (0-based) in order of importance.
Format: [index1, index2, index3, ...]
Example: [2, 5, 0, 8, 12, 3, 7, 1, 9, 4]

JSON array:"""
    
    def _parse_ranking_result(self, result: str) -> List[int]:
        try:
            # Try to find JSON array in the response
            json_match = re.search(r'\[[\d,\s]+\]', result)
            if json_match:
                indices = json.loads(json_match.group())
                return [int(idx) for idx in indices]
        except Exception as e:
            logger.warning(f"Failed to parse JSON from response: {e}")
        
        # Fallback: extract all numbers from the response
        numbers = re.findall(r'\d+', result)
        if numbers:
            return [int(n) for n in numbers]
        
        # If no numbers found, return sequential indices
        logger.warning("No valid indices found in LLM response, using sequential order")
        return list(range(10))
    
    def _get_ranking_reason(self, article: Dict) -> str:
        reasons = []
        
        title_lower = article.get('title', '').lower()
        summary_lower = article.get('summary', '').lower()
        combined = title_lower + ' ' + summary_lower
        
        # Check for innovation and product launches
        if any(term in combined for term in ['breakthrough', 'launches', 'unveils', 'introduces', 'releases', 'debuts']):
            reasons.append("Product Launch")
        
        # Check for major AI models/companies
        if any(term in combined for term in ['gpt', 'claude', 'gemini', 'llama', 'mixtral', 'chatgpt', 'anthropic', 'openai', 'google ai', 'meta ai']):
            reasons.append("Major AI Platform")
        
        # Check for research
        if any(term in combined for term in ['research', 'paper', 'study', 'scientists', 'researchers', 'university', 'mit', 'stanford']):
            reasons.append("Research & Development")
        
        # Check for enterprise/industry applications
        if any(term in combined for term in ['enterprise', 'healthcare', 'education', 'manufacturing', 'retail', 'finance']):
            reasons.append("Industry Application")
        
        # Check for partnerships and collaborations
        if any(term in combined for term in ['partnership', 'collaboration', 'teams up', 'joins', 'alliance']):
            reasons.append("Industry Partnership")
        
        # Check for specific AI technologies
        if any(term in combined for term in ['vision', 'nlp', 'robotics', 'autonomous', 'quantum', 'edge ai', 'ml ops']):
            reasons.append("AI Technology")
        
        # Check for open source
        if any(term in combined for term in ['open source', 'github', 'apache', 'mit license', 'community']):
            reasons.append("Open Source")
            
        return ", ".join(reasons) if reasons else "AI Industry Update"
    
    def _fallback_ranking(self, articles: List[Dict], top_n: int) -> List[Dict]:
        # Sort by relevance score and recency
        sorted_articles = sorted(
            articles,
            key=lambda x: (x.get('ai_relevance_score', 0), x.get('published_date', datetime.min)),
            reverse=True
        )
        
        for i, article in enumerate(sorted_articles[:top_n]):
            article['rank'] = i + 1
            article['ranking_reason'] = "Relevance-based ranking"
            
        return sorted_articles[:top_n]