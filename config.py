import os
from typing import List, Optional
from pydantic import BaseModel, Field
from dotenv import load_dotenv

load_dotenv()

class Config(BaseModel):
    groq_api_key: Optional[str] = Field(default=None, description="Groq API key for LLM ranking (free tier available)")
    power_automate_url: Optional[str] = Field(default=None, description="Power Automate endpoint URL")
    
    rss_feeds: List[str] = Field(
        default_factory=lambda: [
            'https://news.google.com/rss/search?q=artificial+intelligence&hl=en-US&gl=US&ceid=US:en',
            'https://news.google.com/rss/search?q=machine+learning&hl=en-US&gl=US&ceid=US:en',
            'https://news.google.com/rss/search?q=generative+AI&hl=en-US&gl=US&ceid=US:en',
            'https://news.google.com/rss/search?q=ChatGPT+OR+Claude+OR+Gemini&hl=en-US&gl=US&ceid=US:en'
        ],
        description="List of RSS feed URLs to fetch"
    )
    
    ai_keywords: List[str] = Field(
        default_factory=lambda: [
            'AI', 'artificial intelligence', 'machine learning', 'deep learning',
            'neural network', 'GPT', 'LLM', 'large language model', 'generative AI',
            'computer vision', 'NLP', 'natural language processing', 'transformer',
            'chatbot', 'AGI', 'reinforcement learning', 'AI ethics', 'AI safety',
            'diffusion model', 'stable diffusion', 'midjourney', 'DALL-E', 'Claude',
            'ChatGPT', 'Gemini', 'Copilot', 'AI regulation', 'AI governance',
            'prompt engineering', 'fine-tuning', 'embeddings', 'vector database',
            'RAG', 'retrieval augmented generation', 'AI agent', 'multimodal',
            'OpenAI', 'Anthropic', 'Google AI', 'Microsoft AI', 'Meta AI'
        ],
        description="Keywords to identify AI-related news"
    )
    
    hours_lookback: int = Field(default=24, description="Number of hours to look back for news")
    top_n_articles: int = Field(default=10, description="Number of top articles to select")
    
    log_level: str = Field(default="INFO", description="Logging level")
    save_output: bool = Field(default=True, description="Save output to files")
    
    schedule_enabled: bool = Field(default=False, description="Enable scheduled runs")
    schedule_time: str = Field(default="09:00", description="Time to run daily (HH:MM format)")
    
    @classmethod
    def from_env(cls) -> "Config":
        rss_feeds_env = os.getenv('RSS_FEEDS', '')
        rss_feeds = [feed.strip() for feed in rss_feeds_env.split(',') if feed.strip()]
        
        ai_keywords_env = os.getenv('AI_KEYWORDS', '')
        ai_keywords = [kw.strip() for kw in ai_keywords_env.split(',') if kw.strip()]
        
        return cls(
            groq_api_key=os.getenv('GROQ_API_KEY'),
            power_automate_url=os.getenv('POWER_AUTOMATE_URL'),
            rss_feeds=rss_feeds if rss_feeds else cls.model_fields['rss_feeds'].default_factory(),
            ai_keywords=ai_keywords if ai_keywords else cls.model_fields['ai_keywords'].default_factory(),
            hours_lookback=int(os.getenv('HOURS_LOOKBACK', '24')),
            top_n_articles=int(os.getenv('TOP_N_ARTICLES', '10')),
            log_level=os.getenv('LOG_LEVEL', 'INFO'),
            save_output=os.getenv('SAVE_OUTPUT', 'true').lower() == 'true',
            schedule_enabled=os.getenv('SCHEDULE_ENABLED', 'false').lower() == 'true',
            schedule_time=os.getenv('SCHEDULE_TIME', '09:00')
        )
    
    def validate_config(self) -> List[str]:
        issues = []
        
        if not self.groq_api_key:
            issues.append("Warning: Groq API key not configured. Will use fallback ranking.")
        
        if not self.power_automate_url:
            issues.append("Warning: Power Automate URL not configured. Cannot publish to Teams.")
        
        if not self.rss_feeds:
            issues.append("Error: No RSS feeds configured.")
        
        if self.hours_lookback < 1 or self.hours_lookback > 168:
            issues.append("Error: hours_lookback must be between 1 and 168 (1 week).")
        
        if self.top_n_articles < 1 or self.top_n_articles > 50:
            issues.append("Error: top_n_articles must be between 1 and 50.")
        
        return issues