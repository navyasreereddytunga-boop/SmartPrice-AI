"""
scheduler.py — APScheduler background job that scrapes all active products
and fires alerts when prices drop below target.
"""

import logging
import os
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

INTERVAL_MINUTES = int(os.getenv("SCRAPE_INTERVAL_MINUTES", 30))

_scheduler = None


def _run_scrape_job():
    """Core job: scrape all products, update DB, send alerts."""
    from utils.database import (
        get_all_active_products, update_product_price,
        add_price_record, mark_alert_sent, log_alert, get_user_by_id
    )
    from utils.scraper import scrape_product
    from utils.notifications import send_price_alert

    logger.info("⏰ Scheduler: starting scrape job…")
    products = get_all_active_products()
    logger.info(f"  → {len(products)} active products to scrape")

    for p in products:
        try:
            result = scrape_product(p["url"])
            if not result["success"]:
                logger.warning(f"  ✗ [{p['id']}] {p['nickname']}: {result.get('error')}")
                continue

            price = result["price"]
            update_product_price(
                p["id"], price,
                title=result.get("title"),
                image_url=result.get("image_url"),
                rating=result.get("rating"),
                availability=result.get("availability"),
            )
            add_price_record(p["id"], price)
            logger.info(f"  ✓ [{p['id']}] {p['nickname']}: ₹{price}")

            # Alert check
            if price <= p["target_price"] and not p["alert_sent"]:
                user = get_user_by_id(p["user_id"])
                if user:
                    product_full = dict(p)
                    product_full["current_price"] = price
                    alert_results = send_price_alert(product_full, user)

                    for channel, (ok, msg) in alert_results.items():
                        if ok:
                            log_alert(p["user_id"], p["id"], channel, f"Alert sent: {msg}")
                            logger.info(f"    🔔 Alert sent via {channel}")
                        else:
                            logger.warning(f"    ✗ {channel} alert failed: {msg}")

                    mark_alert_sent(p["id"])

        except Exception as e:
            logger.error(f"  ✗ Error on product {p['id']}: {e}")

    logger.info("⏰ Scheduler: scrape job complete.")


def start_scheduler():
    """Start the APScheduler background scheduler (call once at app startup)."""
    global _scheduler
    if _scheduler and _scheduler.running:
        return

    try:
        from apscheduler.schedulers.background import BackgroundScheduler
        _scheduler = BackgroundScheduler(timezone="Asia/Kolkata")
        _scheduler.add_job(
            _run_scrape_job,
            trigger="interval",
            minutes=INTERVAL_MINUTES,
            id="price_scrape",
            replace_existing=True,
        )
        _scheduler.start()
        logger.info(f"✅ Scheduler started — interval: {INTERVAL_MINUTES} min")
    except Exception as e:
        logger.error(f"Scheduler failed to start: {e}")


def stop_scheduler():
    global _scheduler
    if _scheduler and _scheduler.running:
        _scheduler.shutdown(wait=False)
        logger.info("Scheduler stopped.")


def trigger_manual_scrape():
    """Run the scrape job immediately (called from UI)."""
    _run_scrape_job()


def get_scheduler_status() -> dict:
    global _scheduler
    if _scheduler and _scheduler.running:
        job = _scheduler.get_job("price_scrape")
        next_run = str(job.next_run_time) if job else "N/A"
        return {"running": True, "interval_min": INTERVAL_MINUTES, "next_run": next_run}
    return {"running": False, "interval_min": INTERVAL_MINUTES, "next_run": "N/A"}
