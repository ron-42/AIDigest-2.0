#!/usr/bin/env python3

import os
import sys
import logging
from datetime import datetime
from dotenv import load_dotenv
import argparse
import json

from src.rss_fetcher import RSSFeedFetcher
from src.news_filter import AINewsFilter
from src.llm_ranker import LLMRanker
from src.post_generator import PostGenerator
from src.teams_publisher import TeamsPublisher
from src.content_summarizer import ContentSummarizer

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(f'ai_digest_{datetime.now().strftime("%Y%m%d")}.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

class AIDigestPipeline:
    def __init__(self):
        load_dotenv()
        
        self.groq_api_key = os.getenv('GROQ_API_KEY')
        self.power_automate_url = os.getenv('POWER_AUTOMATE_URL')
        
        rss_feeds = os.getenv('RSS_FEEDS', '').split(',')
        self.rss_feeds = [feed.strip() for feed in rss_feeds if feed.strip()]
        
        if not self.rss_feeds:
            self.rss_feeds = [
                'https://news.google.com/rss/search?q=artificial+intelligence&hl=en-US&gl=US&ceid=US:en',
                'https://news.google.com/rss/search?q=machine+learning&hl=en-US&gl=US&ceid=US:en',
                'https://news.google.com/rss/search?q=generative+AI&hl=en-US&gl=US&ceid=US:en'
            ]
        
        ai_keywords = os.getenv('AI_KEYWORDS', '').split(',')
        self.ai_keywords = [kw.strip() for kw in ai_keywords if kw.strip()] or None
        
        self.fetcher = RSSFeedFetcher(self.rss_feeds)
        self.filter = AINewsFilter(self.ai_keywords)
        self.ranker = LLMRanker(self.groq_api_key) if self.groq_api_key else None
        self.summarizer = ContentSummarizer(self.groq_api_key) if self.groq_api_key else None
        self.generator = PostGenerator()
        self.publisher = TeamsPublisher(self.power_automate_url) if self.power_automate_url else None
    
    def run(self, hours: int = 24, top_n: int = 10, publish: bool = True, save_output: bool = True):
        logger.info("=" * 50)
        logger.info("Starting AI Digest Pipeline")
        logger.info(f"Configuration: Hours={hours}, Top N={top_n}, Publish={publish}")
        logger.info("=" * 50)
        
        logger.info("Step 1: Fetching RSS feeds...")
        all_articles = self.fetcher.fetch_all_feeds()
        logger.info(f"Fetched {len(all_articles)} total articles")
        
        logger.info(f"Step 2: Filtering AI-related news from last {hours} hours...")
        filtered_articles = self.filter.filter_ai_news(all_articles, hours=hours)
        logger.info(f"Found {len(filtered_articles)} AI-related articles")
        
        if not filtered_articles:
            logger.warning("No AI-related articles found in the specified time period")
            return None
        
        logger.info(f"Step 3: Ranking and selecting top {top_n} articles...")
        if self.ranker:
            top_articles = self.ranker.rank_and_select_top_news(filtered_articles, top_n=top_n)
        else:
            logger.warning("Groq API key not configured. Using fallback ranking by relevance score.")
            sorted_articles = sorted(
                filtered_articles,
                key=lambda x: (x.get('ai_relevance_score', 0), x['published_date']),
                reverse=True
            )
            top_articles = sorted_articles[:top_n]
            for i, article in enumerate(top_articles):
                article['rank'] = i + 1
        
        logger.info(f"Selected {len(top_articles)} top articles")
        
        logger.info("Step 4: Scraping and summarizing articles...")
        if self.summarizer:
            top_articles = self.summarizer.summarize_articles(top_articles)
            logger.info("Articles summarized with detailed content")
        else:
            logger.warning("Groq API key not configured. Using basic summaries.")
        
        logger.info("Step 5: Generating digest post...")
        digest_content = self.generator.generate_digest_post(top_articles)
        
        if save_output:
            output_file = f"ai_digest_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump({
                    'articles': top_articles,
                    'digest': digest_content
                }, f, indent=2, default=str)
            logger.info(f"Saved output to {output_file}")
            
            markdown_file = f"ai_digest_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
            with open(markdown_file, 'w', encoding='utf-8') as f:
                f.write(digest_content['markdown'])
            logger.info(f"Saved markdown to {markdown_file}")
        
        if publish and self.publisher:
            logger.info("Step 6: Publishing to Microsoft Teams via Power Automate...")
            success = self.publisher.publish_to_teams(digest_content)
            if success:
                logger.info("Successfully published to Teams via Power Automate!")
            else:
                logger.error("Failed to publish to Power Automate/Teams")
        elif publish and not self.publisher:
            logger.warning("Power Automate URL not configured. Skipping Teams publication.")
        
        logger.info("=" * 50)
        logger.info("AI Digest Pipeline completed successfully")
        logger.info("=" * 50)
        
        return digest_content

def main():
    parser = argparse.ArgumentParser(description='AI News Digest Pipeline')
    parser.add_argument('--hours', type=int, default=24, help='Number of hours to look back for news (default: 24)')
    parser.add_argument('--top', type=int, default=10, help='Number of top articles to select (default: 10)')
    parser.add_argument('--no-publish', action='store_true', help='Skip publishing to Teams')
    parser.add_argument('--no-save', action='store_true', help='Skip saving output files')
    parser.add_argument('--test-connection', action='store_true', help='Test Power Automate endpoint connection')
    
    args = parser.parse_args()
    
    try:
        pipeline = AIDigestPipeline()
        
        if args.test_connection:
            if pipeline.publisher:
                success = pipeline.publisher.test_connection()
                if success:
                    print("✅ Power Automate endpoint connection test successful!")
                else:
                    print("❌ Power Automate endpoint connection test failed!")
            else:
                print("❌ Power Automate URL not configured in .env file")
            return
        
        pipeline.run(
            hours=args.hours,
            top_n=args.top,
            publish=not args.no_publish,
            save_output=not args.no_save
        )
        
    except KeyboardInterrupt:
        logger.info("Pipeline interrupted by user")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Pipeline failed: {str(e)}", exc_info=True)
        sys.exit(1)

if __name__ == "__main__":
    main()