#!/usr/bin/env python3

from src.article_scraper import ArticleScraper
from src.content_summarizer import ContentSummarizer
import os
from dotenv import load_dotenv

load_dotenv()

# Test the scraper
scraper = ArticleScraper()

# Test Google News URL
google_url = "https://news.google.com/rss/articles/CBMilwFBVV95cUxQbjBRMlJ3b09wekkxT0wzQ2FWV2o0OHUwU1Y2LVh1cDJ3Y0c4dk5ySWZJM2ZPN0hQTjRNbE9WaUlqRTJXelRLbzRNQWJ3NnU3WkJiN2pnMk1ieVFFdWZpNE9LdnFWaExfZ1BUWDFreDZEaEJHeVVncTVYLTI3dTJOSHhKZzBySEg5S1dHWDNmODkwTzVRcXRv?oc=5"

print("Testing Google News URL...")
result = scraper.scrape_article(google_url)
if result:
    print(f"Scraped URL: {result['url']}")
    print(f"Content length: {len(result['content'])}")
    print(f"First 500 chars: {result['content'][:500]}")
else:
    print("Failed to scrape")

# Test with direct URL
print("\n\nTesting direct URL...")
direct_url = "https://www.fool.com/investing/2024/12/07/this-artificial-intelligence-ai-stock-has-quietly/"
result = scraper.scrape_article(direct_url)
if result:
    print(f"Scraped URL: {result['url']}")
    print(f"Content length: {len(result['content'])}")
    print(f"First 500 chars: {result['content'][:500]}")
    
    # Test summarization
    groq_key = os.getenv('GROQ_API_KEY')
    if groq_key:
        print("\n\nTesting LLM summarization...")
        summarizer = ContentSummarizer(groq_key)
        bullets = summarizer._generate_llm_summary(
            "AI Stock Outperforms Nvidia",
            result['content'],
            "Investment news"
        )
        print("Generated bullets:")
        for bullet in bullets:
            print(f"  • {bullet}")
else:
    print("Failed to scrape")