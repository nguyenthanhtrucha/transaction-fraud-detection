"""Real PostgreSQL transaction/failure checks with a deterministic Redis transport double.
Use REDIS_TEST_URL for the separate real Streams protocol check.
"""
import os
from uuid import uuid4
from unittest.mock import Mock
import pytest
from sqlalchemy import text
from app.db.session import SessionLocal, engine
from app.monitoring import queue as q
from app.core.config import settings
from tests.support.factories import tx

pytestmark = pytest.mark.skipif(os.getenv('TMFD_INTEGRATION') != '1', reason='Dedicated test DB required')

@pytest.fixture
def job(db, entities):
    assert engine.url.database == 'tmfd_rule_str_test'
    accounts, device = entities
    transaction = tx(db, accounts[0].account_id, accounts[1].account_id)
    q.enqueue(db, transaction.transaction_id)
    db.commit()
    return transaction.transaction_id

def state(txid):
    with SessionLocal() as db:
        return dict(db.execute(text('SELECT * FROM transaction_jobs WHERE transaction_id=:id'), {'id':txid}).mappings().one())

def ready(txid):
    with SessionLocal.begin() as db:
        db.execute(text("UPDATE transaction_jobs SET available_at=now()-interval '1 second' WHERE transaction_id=:id"), {'id':txid})

def deliver(r, txid, evaluator=None):
    q.dispatch(r)
    q.process(r, '1-0', {'transaction_id':str(txid),'generation':str(state(txid)['generation'])}, evaluator)

def test_outbox_survives_redis_outage(job):
    r = Mock(); r.xadd.side_effect = ConnectionError('offline')
    with pytest.raises(ConnectionError): q.dispatch(r)
    assert state(job)['status'] == 'READY'
    deliver(Mock(), job)
    assert state(job)['status'] == 'DONE'

def test_duplicate_ack_after_commit_and_republish(job):
    r = Mock(); deliver(r, job)
    assert state(job)['attempts'] == 1
    q.process(r, '2-0', {'transaction_id':str(job),'generation':'0'})
    assert state(job)['attempts'] == 1
    assert r.pipeline.return_value.execute.call_count == 2

def test_retry_rolls_back_business_writes_then_dlq_and_redrive(job, client, actors, monkeypatch):
    monkeypatch.setattr(settings, 'queue_max_attempts', 2)
    def fail(db, txid, threshold, **kwargs):
        db.execute(text("UPDATE transactions SET status='PROCESSING' WHERE transaction_id=:id"), {'id':txid})
        raise ValueError('private information must not be persisted')
    r = Mock(); deliver(r,job,fail)
    assert state(job)['status'] == 'READY' and state(job)['attempts'] == 1
    with SessionLocal() as session:
        assert session.scalar(text('SELECT status FROM transactions WHERE transaction_id=:id'), {'id':job}) == 'PENDING'
    # An old generation cannot consume another retry.
    q.process(r,'old',{'transaction_id':str(job),'generation':'0'},fail)
    assert state(job)['attempts'] == 1
    ready(job); deliver(r,job,fail)
    assert state(job)['status'] == 'DEAD' and state(job)['last_error'] == 'ValueError'
    q.dispatch(r)
    assert state(job)['dlq_published']
    body={'expected_generation':state(job)['generation'],'reason':'Corrected failed dependency'}
    path=f'/queue/jobs/{job}/redrive'
    assert client.post(path,json=body,headers=actors['ANALYST']['headers']).status_code == 403
    assert client.post(path,json=body,headers=actors['ADMIN']['headers']).status_code == 200
    assert client.post(path,json=body,headers=actors['ADMIN']['headers']).status_code == 409
    deliver(r,job)
    assert state(job)['status'] == 'DONE'

def test_ack_failure_does_not_repeat_evaluation(job):
    r=Mock(); r.pipeline.return_value.execute.side_effect=ConnectionError('lost ack')
    with pytest.raises(ConnectionError): deliver(r,job)
    assert state(job)['status']=='DONE'
    q.process(Mock(),'reclaimed',{'transaction_id':str(job),'generation':'0'}, Mock(side_effect=AssertionError('must skip')))

def test_queued_job_recovers_after_stream_loss(job):
    first=Mock(); q.dispatch(first)
    assert state(job)['status']=='QUEUED'
    ready(job)
    replacement=Mock(); q.dispatch(replacement)
    assert any(call.args[1]['transaction_id']==str(job) for call in replacement.xadd.call_args_list)
    q.process(replacement,'new',{'transaction_id':str(job),'generation':'0'})
    assert state(job)['status']=='DONE'

def test_process_crash_counts_attempt_and_expires_to_dlq(job, monkeypatch):
    monkeypatch.setattr(settings, 'queue_max_attempts', 1)
    def crash(*args, **kwargs):
        raise KeyboardInterrupt('simulated abrupt worker termination')
    with pytest.raises(KeyboardInterrupt):
        deliver(Mock(),job,crash)
    assert state(job)['status']=='RUNNING' and state(job)['attempts']==1
    ready(job); q.dispatch(Mock())
    assert state(job)['status']=='DEAD'
    assert state(job)['last_error']=='WorkerLeaseExpired'

def test_retry_backoff_is_capped(monkeypatch):
    monkeypatch.setattr(settings,'queue_retry_base_seconds',5)
    monkeypatch.setattr(settings,'queue_retry_max_seconds',20)
    assert [q.retry_delay(x) for x in [1,2,3,4,100]] == [5,10,20,20,20]

def test_enqueue_rollback_is_atomic(db, entities):
    accounts,_=entities
    transaction=tx(db,accounts[0].account_id,accounts[1].account_id)
    txid=transaction.transaction_id
    q.enqueue(db,txid)
    db.rollback()
    with SessionLocal() as session:
        for table in ['transactions','transaction_jobs']:
            assert session.scalar(text(f'SELECT count(*) FROM {table} WHERE transaction_id=:id'),{'id':txid})==0

def test_real_redis_stream_protocol(job, monkeypatch):
    url=os.getenv('REDIS_TEST_URL')
    if not url: pytest.skip('Set REDIS_TEST_URL to test a real Redis-compatible server')
    monkeypatch.setattr(settings,'redis_url',url)
    monkeypatch.setattr(settings,'queue_stream','tmfd:test:'+uuid4().hex)
    r=q.client()
    try:
        q.ensure_group(r); q.ensure_group(r)
        q.dispatch(r)
        batch=r.xreadgroup(settings.queue_group,'integration',{settings.queue_stream:'>'},count=100)
        for _, messages in batch:
            for message_id, fields in messages: q.process(r,message_id,fields)
        assert state(job)['status']=='DONE'
        assert r.xpending(settings.queue_stream,settings.queue_group)['pending']==0
        assert r.xlen(settings.queue_stream)==0
        assert r.xautoclaim(settings.queue_stream,settings.queue_group,'recovery',0,'0-0')[1]==[]
        # Recover a delivery consumed by a worker that disappeared before processing.
        mid=r.xadd(settings.queue_stream,{'transaction_id':str(job),'generation':'0'})
        r.xreadgroup(settings.queue_group,'lost-worker',{settings.queue_stream:'>'},count=1)
        reclaimed=r.xautoclaim(settings.queue_stream,settings.queue_group,'replacement',0,'0-0')[1]
        assert reclaimed[0][0]==mid
        q.process(r,*reclaimed[0])
        assert state(job)['attempts']==1
    finally:
        r.delete(settings.queue_stream,settings.queue_stream+':dlq',settings.queue_stream+':invalid')
        r.close()
