"""Take click events from Redis and add them to the counts in PostgreSQL."""

import logging
import os
import signal
import time

import psycopg
import redis

DATABASE_URL = os.environ["DATABASE_URL"]
REDIS_URL = os.environ["REDIS_URL"]
CLICK_QUEUE = "clicks"

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("worker")

running = True


def stop(signum, frame):
    """Kubernetes and Docker send SIGTERM before stopping a container."""
    global running
    running = False


def main():
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    queue = redis.Redis.from_url(REDIS_URL, decode_responses=True, socket_timeout=10)
    log.info("Worker started")

    while running:
        code = None
        try:
            item = queue.brpop(CLICK_QUEUE, timeout=1)
            if item is None:
                continue
            code = item[1]
            with psycopg.connect(DATABASE_URL, connect_timeout=3) as conn:
                conn.execute("UPDATE links SET clicks = clicks + 1 WHERE code = %s", (code,))
            log.info("Counted click for %s", code)
        except (redis.RedisError, psycopg.Error) as error:
            log.warning("Will retry: %s", error)
            if code:
                try:
                    queue.rpush(CLICK_QUEUE, code)  # put the click back
                except redis.RedisError:
                    log.error("Lost a click for %s", code)
            time.sleep(2)

    log.info("Worker stopped")


if __name__ == "__main__":
    main()
