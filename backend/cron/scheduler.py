from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.jobstores.memory import MemoryJobStore
from apscheduler.executors.pool import ThreadPoolExecutor
from .jobs import full_scrape_job, fast_update_job, cleanup_job
import logging

logger = logging.getLogger(__name__)

jobstores = {
    'default': MemoryJobStore()
}
executors = {
    'default': ThreadPoolExecutor(2)
}
job_defaults = {
    'coalesce': False,
    'max_instances': 1
}

scheduler = BackgroundScheduler(jobstores=jobstores, executors=executors, job_defaults=job_defaults)

def start_scheduler():
    logger.info("Initializing APScheduler...")
    
    # 1. Full Scrape (every 4 hours at 2am, 6am, 10am, 2pm, 6pm, 10pm)
    scheduler.add_job(full_scrape_job, 'cron', hour='2,6,10,14,18,22', id='full_scrape', replace_existing=True)
    
    # 2. Fast Update (Blinkit + Zepto only, every 1 hour)
    scheduler.add_job(fast_update_job, 'cron', minute=0, id='fast_update', replace_existing=True)
    
    # 3. Cleanup Job (every day at 2am)
    scheduler.add_job(cleanup_job, 'cron', hour=2, minute=30, id='cleanup', replace_existing=True)
    
    scheduler.start()
    logger.info("Scheduler started successfully.")
