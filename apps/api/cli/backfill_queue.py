"""Explicit, bounded recovery of pre-Redis PENDING transactions; preview by default."""
import argparse
import sys
from pathlib import Path
from sqlalchemy import text
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.db.session import SessionLocal
from app.monitoring.queue import enqueue

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--limit',type=int,default=100)
    parser.add_argument('--enqueue',action='store_true')
    args=parser.parse_args()
    if not 1 <= args.limit <= 10000: parser.error('--limit must be 1..10000')
    with SessionLocal.begin() as db:
        ids=db.scalars(text('''SELECT t.transaction_id FROM transactions t
            LEFT JOIN transaction_jobs j USING(transaction_id)
            WHERE t.status='PENDING' AND j.transaction_id IS NULL
            ORDER BY t.received_at,t.transaction_id LIMIT :limit'''),{'limit':args.limit}).all()
        if args.enqueue:
            for txid in ids: enqueue(db,txid)
        print({'mode':'enqueue' if args.enqueue else 'preview','selected':len(ids)})

if __name__=='__main__': main()
