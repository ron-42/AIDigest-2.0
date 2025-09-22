# AI Digest - Automated AI News Aggregation Pipeline

An automated workflow that fetches, filters, ranks, and publishes the top AI news to Microsoft Teams.

## Features

- **RSS Feed Aggregation**: Fetches news from multiple RSS feeds (Google News, etc.)
- **AI-Focused Filtering**: Identifies AI-related news using keyword matching
- **Smart Ranking**: Uses Groq's free API with open-source models (Mixtral/Llama) to rank and select the top 10 most important articles
- **Power Automate Integration**: Posts to Microsoft Teams via Power Automate HTTP endpoint
- **Flexible Scheduling**: Can run on-demand or on a schedule
- **Free to Use**: Leverages Groq's free tier for LLM capabilities

## Workflow

```
RSS Feeds → Filter AI News (24h) → LLM Ranking (Top 10) → Generate Post → Publish to Teams
```

## Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Environment

Copy `.env.example` to `.env` and fill in your credentials:

```bash
cp .env.example .env
```

Edit `.env`:
- `GROQ_API_KEY`: Your Groq API key (get free at https://console.groq.com)
- `POWER_AUTOMATE_URL`: Your Power Automate HTTP endpoint URL
- `RSS_FEEDS`: Comma-separated list of RSS feed URLs (optional)
- `AI_KEYWORDS`: Custom AI-related keywords for filtering (optional)

### 3. Set up Power Automate Flow

1. Create a Power Automate flow with HTTP trigger
2. Configure it to receive JSON with schema:
   ```json
   {
     "type": "object",
     "properties": {
       "subject": {"type": "string"},
       "message": {"type": "string"}
     }
   }
   ```
3. Add action to post to Teams channel
4. Copy the HTTP POST URL from the trigger
5. Add the URL to your `.env` file as `POWER_AUTOMATE_URL`

## Usage

### Run Once

```bash
python main.py
```

### Command Line Options

```bash
# Look back 48 hours instead of 24
python main.py --hours 48

# Select top 20 articles instead of 10
python main.py --top 20

# Run without publishing to Teams (dry run)
python main.py --no-publish

# Test Power Automate connection
python main.py --test-connection
```

### Schedule Daily Runs

To run the digest automatically every day:

1. Set `SCHEDULE_ENABLED=true` in `.env`
2. Set `SCHEDULE_TIME=09:00` (or your preferred time)
3. Run the scheduler:

```bash
python scheduler.py
```

### Using System Scheduler (cron/Task Scheduler)

#### Linux/Mac (cron)
```bash
# Edit crontab
crontab -e

# Add this line to run daily at 9 AM
0 9 * * * cd /path/to/AIDigest && /usr/bin/python3 main.py
```

#### Windows (Task Scheduler)
1. Open Task Scheduler
2. Create Basic Task
3. Set trigger to Daily at your preferred time
4. Set action to start `python.exe` with argument `main.py`
5. Set working directory to the AIDigest folder

## Output Files

The pipeline generates:
- `ai_digest_YYYYMMDD_HHMMSS.json` - Full data including articles and digest
- `ai_digest_YYYYMMDD_HHMMSS.md` - Markdown formatted digest
- `ai_digest_YYYYMMDD.log` - Execution logs

## Project Structure

```
AIDigest/
├── src/
│   ├── rss_fetcher.py      # RSS feed fetching
│   ├── news_filter.py      # AI news filtering
│   ├── llm_ranker.py       # LLM-based ranking
│   ├── post_generator.py   # Digest generation
│   └── teams_publisher.py  # Power Automate/Teams publishing
├── main.py                 # Main pipeline
├── scheduler.py           # Schedule runner
├── config.py              # Configuration
├── requirements.txt       # Dependencies
├── .env.example          # Environment template
└── README.md             # Documentation
```

## Customization

### Add RSS Feeds

Edit `.env`:
```
RSS_FEEDS=https://feed1.com/rss,https://feed2.com/rss
```

### Modify AI Keywords

Edit `.env`:
```
AI_KEYWORDS=quantum computing,robotics,automation
```

### Change Ranking Criteria

Modify the ranking prompt in `src/llm_ranker.py` to adjust how articles are prioritized.

## Troubleshooting

### No articles found
- Check if RSS feeds are accessible
- Verify time window (--hours parameter)
- Review AI keywords in filter

### Teams posting fails
- Verify Power Automate URL is correct
- Test connection: `python main.py --test-connection`
- Check Power Automate flow is active
- Verify Teams channel permissions in the flow

### LLM ranking not working
- Verify Groq API key is valid (get free key at https://console.groq.com)
- Check Groq API rate limits (free tier has generous limits)
- Falls back to relevance score ranking if API fails

## Getting a Free Groq API Key

1. Visit https://console.groq.com
2. Sign up for a free account
3. Navigate to API Keys section
4. Create a new API key
5. Copy the key to your `.env` file

Groq's free tier includes:
- Access to Mixtral, Llama, and other open-source models
- Generous rate limits for personal use
- Fast inference speeds

## License

MIT