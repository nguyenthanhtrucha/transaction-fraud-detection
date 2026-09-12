"""PostgreSQL outbox + Redis Streams. PostgreSQL locks fence duplicate delivery.

Redis acknowledgements happen only after the database commit. Expired queued
jobs are republished, so losing the Redis volume does not lose accepted jobs.
"""
import logging
import socket
import time
import uuid
from decimal import Decimal

import redis
from sqlalchemy import text
from app.core.config import settings
from app.db.session import SessionLocal
from app.monitoring import system_config
from app.realtime import events
from app.monitoring.pipeline import evaluate_transaction

log = logging.getLogger(__name__)


def current_threshold():
    """Alert threshold from system_config, falling back to the env default."""
    try:
        with SessionLocal() as db:
            return system_config.get_alert_threshold(db)
    except Exception:
        return Decimal(str(settings.default_alert_threshold))

def client():
    return redis.Redis.from_url(settings.redis_url, decode_responses=True,
                               socket_connect_timeout=3, socket_timeout=5)

def enqueue(db, transaction_id):
    db.execute(text('INSERT INTO transaction_jobs(transaction_id) VALUES (:id) ON CONFLICT DO NOTHING'),
               {'id': transaction_id})

def retry_delay(attempt):
    return min(settings.queue_retry_max_seconds,
               settings.queue_retry_base_seconds * 2 ** min(max(attempt - 1, 0), 30))

def ensure_group(r):
    try:
        r.xgroup_create(settings.queue_stream, settings.queue_group, id='0', mkstream=True)
    except redis.ResponseError as exc:
        if 'BUSYGROUP' not in str(exc):
            raise

def dispatch(r):
    """Publish under a DB lock; a crash before commit produces harmless duplicates."""
    with SessionLocal.begin() as db:
        jobs = db.execute(text("""SELECT * FROM transaction_jobs
          WHERE (status IN ('READY','QUEUED','RUNNING') AND available_at <= now())
             OR (status='DEAD' AND NOT dlq_published)
          ORDER BY available_at LIMIT 50 FOR UPDATE SKIP LOCKED""")).mappings().all()
        for job in jobs:
            dead = job['status'] == 'DEAD' or job['attempts'] >= settings.queue_max_attempts
            generation = job['generation'] + (1 if job['status'] == 'RUNNING' else 0)
            r.xadd(settings.queue_stream + ':dlq' if dead else settings.queue_stream,
                   {'transaction_id': str(job['transaction_id']), 'generation': generation})
            db.execute(text("""UPDATE transaction_jobs SET
              status=:status, dlq_published=:dead, updated_at=now(), generation=:generation,
              last_error=CASE WHEN status='RUNNING' THEN 'WorkerLeaseExpired' ELSE last_error END,
              available_at=now() + :delay * interval '1 second'
              WHERE transaction_id=:id"""),
              {'id': job['transaction_id'], 'status': 'DEAD' if dead else 'QUEUED',
               'dead': dead, 'delay': settings.queue_visibility_seconds, 'generation': generation})
    return len(jobs)

def process(r, message_id, fields, evaluator=None):
    evaluator = evaluator or evaluate_transaction
    # Malformed messages go to a separate DLQ without blocking the consumer.
    try:
        txid = uuid.UUID(fields['transaction_id'])
        generation = int(fields['generation'])
    except (KeyError, ValueError, TypeError):
        r.xadd(settings.queue_stream + ':invalid', {'message_id': message_id})
        acknowledge(r, message_id)
        return
    claimed = False
    with SessionLocal.begin() as db:
        job = db.execute(text('SELECT * FROM transaction_jobs WHERE transaction_id=:id FOR UPDATE'),
                         {'id': txid}).mappings().first()
        if job and job['status'] == 'QUEUED' and job['generation'] == generation:
            attempt = job['attempts'] + 1
            db.execute(text("""UPDATE transaction_jobs SET status='RUNNING', attempts=:attempt,
              available_at=now() + :delay * interval '1 second', updated_at=now()
              WHERE transaction_id=:id"""),
              {'id':txid, 'attempt':attempt, 'delay':settings.queue_visibility_seconds})
            claimed = True
    # The claim is committed separately so abrupt process termination counts as an attempt.
    # Evaluation holds the same job row lock: expiry cannot race an active DB transaction.
    outcome = None
    if claimed:
        with SessionLocal.begin() as db:
            job = db.execute(text('SELECT * FROM transaction_jobs WHERE transaction_id=:id FOR UPDATE'),
                             {'id':txid}).mappings().one()
            if job['status'] != 'RUNNING' or job['generation'] != generation:
                acknowledge(r, message_id)
                return
            try:
                with db.begin_nested():
                    outcome = evaluator(db, txid, current_threshold(), commit=False)
                    db.flush()
                db.execute(text("UPDATE transaction_jobs SET status='DONE', attempts=:attempt, last_error=NULL, updated_at=now() WHERE transaction_id=:id"),
                           {'id': txid, 'attempt': attempt})
            except Exception as exc:
                outcome = None
                # Only exception class is persisted: exception strings may contain customer data.
                dead = attempt >= settings.queue_max_attempts
                db.execute(text("""UPDATE transaction_jobs SET status=:status,
                  attempts=:attempt, generation=generation+1, last_error=:error,
                  available_at=now() + :delay * interval '1 second', updated_at=now()
                  WHERE transaction_id=:id"""),
                  {'id': txid, 'status': 'DEAD' if dead else 'READY', 'attempt': attempt,
                   'error': type(exc).__name__, 'delay': retry_delay(attempt)})
                log.warning('Job %s failed (%s), attempt %s', txid, type(exc).__name__, attempt)
        # Publish only after the database transaction above has committed.
        if outcome:
            # The row was durably evaluated above.  The console can now replace
            # the PENDING feed item with its final score/status without polling.
            events.publish({
                'type': 'transaction.updated',
                'transaction_id': outcome.get('transaction_id', str(txid)),
                'status': outcome.get('status'),
                'risk_score': outcome.get('risk_score'),
                'risk_level': outcome.get('risk_level'),
            })
        if outcome and outcome.get('alert_created'):
            events.publish({
                'type': 'alert.created',
                'alert_id': outcome.get('alert_id'),
                'alert_code': outcome.get('alert_code'),
                'transaction_ref': outcome.get('transaction_ref'),
                'transaction_id': outcome.get('transaction_id', str(txid)),
                'risk_score': outcome.get('risk_score'),
                'risk_level': outcome.get('risk_level'),
                'status': outcome.get('status'),
            })
    acknowledge(r, message_id)

def acknowledge(r, message_id):
    # Execute both commands atomically: a disconnect after XACK must not leave
    # an acknowledged entry that no consumer will reclaim for deletion.
    pipeline = r.pipeline(transaction=True)
    pipeline.xack(settings.queue_stream, settings.queue_group, message_id)
    pipeline.xdel(settings.queue_stream, message_id)
    pipeline.execute()

def run():
    logging.basicConfig(level=logging.INFO)
    r = client()
    consumer = socket.gethostname() + '-' + uuid.uuid4().hex[:8]
    while True:
        try:
            ensure_group(r)
            r.set(settings.queue_stream + ':worker-heartbeat', consumer, ex=300)
            dispatch(r)
            reclaimed = r.xautoclaim(settings.queue_stream, settings.queue_group, consumer,
                                     settings.queue_visibility_seconds * 1000, '0-0', count=20)
            messages = reclaimed[1]
            if not messages:
                batches = r.xreadgroup(settings.queue_group, consumer,
                                      {settings.queue_stream: '>'}, count=20, block=1000)
                messages = batches[0][1] if batches else []
            for message_id, fields in messages:
                process(r, message_id, fields)
        except Exception as exc:
            log.warning('Worker reconnecting after %s', type(exc).__name__)
            time.sleep(2)
