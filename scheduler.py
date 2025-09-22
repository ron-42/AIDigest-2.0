#!/usr/bin/env python3

import schedule
import time
import logging
from datetime import datetime
from main import AIDigestPipeline
from config import Config

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

def run_digest():
    try:
        logger.info("Starting scheduled AI Digest run...")
        pipeline = AIDigestPipeline()
        pipeline.run()
        logger.info("Scheduled run completed successfully")
    except Exception as e:
        logger.error(f"Scheduled run failed: {str(e)}", exc_info=True)

def main():
    config = Config.from_env()
    
    if not config.schedule_enabled:
        logger.info("Scheduler is disabled. Set SCHEDULE_ENABLED=true to enable.")
        return
    
    schedule_time = config.schedule_time
    logger.info(f"Scheduler starting. Will run daily at {schedule_time}")
    
    schedule.every().day.at(schedule_time).do(run_digest)
    
    logger.info("Scheduler is running. Press Ctrl+C to stop.")
    logger.info(f"Next run scheduled for: {schedule_time}")
    
    while True:
        try:
            schedule.run_pending()
            time.sleep(60)
        except KeyboardInterrupt:
            logger.info("Scheduler stopped by user")
            break
        except Exception as e:
            logger.error(f"Scheduler error: {str(e)}", exc_info=True)
            time.sleep(60)

if __name__ == "__main__":
    main()