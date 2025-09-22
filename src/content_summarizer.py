from groq import Groq
from typing import List, Dict, Optional
import logging
from src.article_scraper import ArticleScraper
import time

logger = logging.getLogger(__name__)

class ContentSummarizer:
    def __init__(self, groq_api_key: str):
        self.client = Groq(api_key=groq_api_key)
        self.model = "llama-3.3-70b-versatile"
        self.scraper = ArticleScraper()
        
    def summarize_articles(self, articles: List[Dict]) -> List[Dict]:
        """Add detailed summaries to articles by scraping and summarizing content"""
        logger.info(f"Starting to summarize {len(articles)} articles")
        
        for i, article in enumerate(articles):
            try:
                logger.info(f"Processing article {i+1}/{len(articles)}: {article.get('title', '')[:50]}...")
                
                # Scrape article content
                scraped = self.scraper.scrape_article(article['link'])
                
                if scraped and scraped['content'] and len(scraped['content']) > 100:
                    # Generate summary using LLM
                    logger.info(f"Scraped {len(scraped['content'])} characters, generating LLM summary...")
                    summary_bullets = self._generate_llm_summary(
                        article['title'],
                        scraped['content'],
                        article.get('ranking_reason', '')
                    )
                    article['summary_bullets'] = summary_bullets
                    article['has_detailed_summary'] = True
                else:
                    # Fallback to basic summary
                    logger.warning(f"Could not scrape sufficient content, using fallback summary")
                    article['summary_bullets'] = self._generate_fallback_summary(article)
                    article['has_detailed_summary'] = False
                
                # Rate limiting to avoid overwhelming servers
                time.sleep(0.5)
                
            except Exception as e:
                logger.error(f"Error summarizing article {article.get('title', '')}: {str(e)}")
                article['summary_bullets'] = self._generate_fallback_summary(article)
                article['has_detailed_summary'] = False
        
        return articles
    
    def _generate_llm_summary(self, title: str, content: str, ranking_reason: str) -> List[str]:
        """Generate bullet point summary using LLM"""
        try:
            # If content is too short, enhance with title context
            if len(content) < 500:
                content = self._enhance_content_from_title(title, content, ranking_reason)
            
            prompt = f"""Article Title: {title}

Article Content:
{content[:3000]}

Task: Create exactly 4 SHORT bullet points (max 15 words each) summarizing this article.

Rules:
- Each bullet MUST be under 15 words
- Focus on facts, not speculation
- Cover: main news, key details, impact, significance
- No generic statements or fluff

Format as 4 bullet points starting with "• "

Bullet points:"""

            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are an AI news analyst. Create SHORT, factual bullet points (max 15 words each). Be specific and concise."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.3,
                max_tokens=300,
                top_p=0.9
            )
            
            summary_text = response.choices[0].message.content
            
            # Parse bullet points from response
            bullets = []
            for line in summary_text.split('\n'):
                line = line.strip()
                if line.startswith('•') or line.startswith('-') or line.startswith('*'):
                    bullet = line.lstrip('•-* ').strip()
                    if bullet and len(bullet) > 10:
                        bullets.append(bullet)
            
            # Ensure we have 3-5 bullets
            if len(bullets) < 3:
                bullets.extend(self._generate_fallback_summary({'title': title, 'ranking_reason': ranking_reason}))
            
            return bullets[:5]
            
        except Exception as e:
            logger.error(f"LLM summarization error: {str(e)}")
            return self._generate_fallback_summary({'title': title, 'ranking_reason': ranking_reason})
    
    def _enhance_content_from_title(self, title: str, content: str, ranking_reason: str) -> str:
        """Enhance short content with context from title"""
        enhanced = f"News Article: {title}\n\n"
        
        if ranking_reason:
            enhanced += f"Category: {ranking_reason}\n\n"
        
        # Extract key information from title
        title_lower = title.lower()
        
        if 'stock' in title_lower and 'nvidia' in title_lower:
            enhanced += "This article discusses AI stock performance, particularly comparing companies to Nvidia's market position. "
        
        if 'outperformed' in title_lower:
            enhanced += "The article highlights companies that have shown stronger performance than market leaders. "
        
        if any(company in title_lower for company in ['openai', 'meta', 'google', 'microsoft', 'anthropic']):
            enhanced += "This covers developments from major AI technology companies. "
        
        if 'infrastructure' in title_lower or 'data center' in title_lower:
            enhanced += "The article focuses on AI infrastructure investments and data center developments. "
        
        if 'million' in title or 'billion' in title:
            enhanced += "This involves significant financial investments or valuations in the AI sector. "
        
        enhanced += f"\n\nAvailable content: {content}"
        
        return enhanced
    
    def _generate_fallback_summary(self, article: Dict) -> List[str]:
        """Generate intelligent summary using LLM when scraping fails"""
        title = article.get('title', '')
        ranking_reason = article.get('ranking_reason', '')
        
        # Use LLM to generate contextual bullets from title
        try:
            prompt = f"""Create 4 SHORT, SPECIFIC bullet points about this AI news:

Title: {title}

Requirements:
- Maximum 15 words per bullet
- Be specific (mention companies, numbers, technologies)
- No repetition between bullets
- Cover different aspects: WHO did WHAT, HOW/WHY, IMPACT, CONTEXT

Example good bullets:
• AMD's new AI chip beats Nvidia's H100 in benchmark tests
• €600 million funding will build 5 new data centers by 2025
• OpenAI's Sora creates 60-second videos from text prompts
• Microsoft integrates GPT-4 into Office suite for 365 million users

Format: Start each with "• "

Bullet points:"""

            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are an AI news analyst. Create SHORT bullet points (max 15 words). Be specific and factual."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.4,
                max_tokens=250,
                top_p=0.9
            )
            
            summary_text = response.choices[0].message.content
            bullets = []
            for line in summary_text.split('\n'):
                line = line.strip()
                if line.startswith('•') or line.startswith('-'):
                    bullet = line.lstrip('•- ').strip()
                    if bullet:
                        bullets.append(bullet)
            
            if len(bullets) >= 3:
                return bullets[:4]
                
        except Exception as e:
            logger.error(f"Fallback LLM generation failed: {str(e)}")
        
        # Ultimate fallback if LLM fails
        bullets = []
        title_lower = title.lower()
        
        if '-' in title:
            parts = title.split('-')
            source = parts[-1].strip()
            bullets.append(f"Report from {source}")
        
        if 'stock' in title_lower:
            bullets.append("Analysis of AI stock market performance")
        elif 'openai' in title_lower:
            bullets.append("OpenAI developments and initiatives")
        else:
            bullets.append("Latest AI industry developments")
            
        bullets.append("Click for full article details")
        
        return bullets[:4]