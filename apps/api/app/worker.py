"""Background worker entry point: `python -m app.worker`.

Consumes the transaction queue (PostgreSQL outbox + Redis Streams) and runs the
monitoring pipeline for every accepted transaction; see app.monitoring.queue.
"""
from app.monitoring.queue import run

if __name__ == '__main__':
    run()
