"""Queue administration (Administrator): health, job listing and dead-letter redrive."""
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.audit.service import write_audit
from app.core.config import settings
from app.core.errors import Conflict, NotFound
from app.db.models import User
from app.monitoring.queue import client

JOB_STATUSES = ('READY', 'QUEUED', 'RUNNING', 'DONE', 'DEAD')


def queue_status(db: Session) -> dict:
    counts = dict(db.execute(text('SELECT status, count(*) FROM transaction_jobs GROUP BY status')).all())
    try:
        with client() as r:
            connected = bool(r.ping())
            worker_recent = bool(r.exists(settings.queue_stream + ':worker-heartbeat'))
    except Exception:
        connected = False
        worker_recent = False
    return {'redis_connected': connected, 'worker_seen_in_last_300_seconds': worker_recent,
            'jobs': {s: counts.get(s, 0) for s in JOB_STATUSES}}


def list_jobs(db: Session, status: str, limit: int, offset: int) -> list[dict]:
    return [dict(row) for row in db.execute(text('''SELECT j.*, t.transaction_ref FROM transaction_jobs j
      JOIN transactions t USING (transaction_id)
      WHERE j.status=:status ORDER BY j.updated_at DESC, j.transaction_id LIMIT :limit OFFSET :offset'''),
      {'status': status, 'limit': limit, 'offset': offset}).mappings()]


def redrive_job(db: Session, transaction_id, expected_generation: int, reason: str, user: User) -> dict:
    job = db.execute(text('''SELECT j.*, t.transaction_ref FROM transaction_jobs j
      JOIN transactions t USING (transaction_id) WHERE j.transaction_id=:id FOR UPDATE OF j'''),
                     {'id': transaction_id}).mappings().first()
    if not job:
        raise NotFound('Không tìm thấy job')
    if job['status'] != 'DEAD' or job['generation'] != expected_generation:
        raise Conflict('Job đã thay đổi hoặc không thuộc DLQ; tải lại dữ liệu')
    db.execute(text("""UPDATE transaction_jobs SET status='READY', attempts=0,
      generation=generation+1, available_at=now(), updated_at=now(), dlq_published=false,
      last_error=NULL WHERE transaction_id=:id"""), {'id': transaction_id})
    write_audit(db, user_id=user.user_id, action='REDRIVE_JOB', target_table='transaction_jobs',
                target_id=str(transaction_id), target_code=job['transaction_ref'],
                before_value={'status': 'DEAD', 'attempts': job['attempts'], 'generation': job['generation']},
                after_value={'status': 'READY', 'generation': job['generation'] + 1}, reason=reason)
    db.commit()
    return {'transaction_id': transaction_id, 'status': 'READY', 'generation': job['generation'] + 1}
