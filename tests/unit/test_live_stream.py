"""The live simulator never reports an event from the future.

Regression: inside the Docker VM the wall clock can step back while the simulator
waits for a step; it then sent `occurred_at` slightly in the future and the ingestion
API rejected the transaction with 422.
"""
import random
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from database.simulator import live_stream
from database.generators.model import ScenarioResult


class RecordingSender:
    def __init__(self):
        self.sent = []

    def transaction(self, tx):
        self.sent.append((tx.occurred_at, datetime.now(timezone.utc)))
        return 'ok'

    def auth_event(self, event):
        self.sent.append((event.occurred_at, datetime.now(timezone.utc)))
        return 'ok'


def scenario(ctx):
    result = ScenarioResult('T-LIVE', 'Ba lệnh chuyển trong 10 phút', {'FRD-01'})
    for minutes in (0, 5, 10):
        result.transactions.append(ctx.factory.make(ctx.at(timedelta(minutes=minutes)), 'TRANSFER',
                                                    'MOBILE_BANKING', 100_000, '100000000001', '100000000002'))
    return result


def test_scenario_steps_are_never_sent_in_the_future(monkeypatch):
    monkeypatch.setitem(live_stream.BY_CODE, 't_live', scenario)
    # Waking up immediately = the wall clock is still behind every planned moment,
    # which is exactly what a clock step-back during the wait looks like.
    monkeypatch.setattr(live_stream, 'time', SimpleNamespace(sleep=lambda seconds: None))
    sender = RecordingSender()
    live_stream.play_scenario('t_live', live_stream.LiveContext(random.Random(1), SimpleNamespace()), sender)
    assert len(sender.sent) == 3
    assert all(occurred <= sent_at for occurred, sent_at in sender.sent)
