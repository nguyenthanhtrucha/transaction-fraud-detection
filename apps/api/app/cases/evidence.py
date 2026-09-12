"""Case evidence: tamper-evident file storage.

SHA-256 and size are recorded at upload; every download, STR/SAR snapshot, approval
and PDF export re-checks the file against them. Only the Analyst who owns the case
attaches evidence, and only while the case is under investigation.
"""
import hashlib
from pathlib import Path

from sqlalchemy.orm import Session

from app.audit.service import write_audit
from app.core.config import settings
from app.core.errors import Conflict, Forbidden, Invalid, NotFound, PayloadTooLarge
from app.core.ids import uuid7
from app.db.models import Case, CaseActivity, Evidence, User


def evidence_root() -> Path:
    root = Path(settings.evidence_storage_dir).resolve()
    root.mkdir(parents=True, exist_ok=True)
    return root


def verified_evidence_path(evidence: Evidence) -> Path:
    root = evidence_root()
    path = (root / evidence.storage_path).resolve()
    if not path.is_relative_to(root) or not path.is_file():
        raise Conflict('Tệp bằng chứng không tồn tại hoặc đường dẫn không hợp lệ')
    digest = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(65536), b''):
            digest.update(block)
    if digest.hexdigest() != evidence.sha256 or path.stat().st_size != evidence.file_size_bytes:
        raise Conflict('Hash hoặc kích thước bằng chứng không khớp; không được duyệt/xuất báo cáo')
    return path


def public_evidence(row: Evidence, uploader=None) -> dict:
    return {'evidence_id': str(row.evidence_id), 'evidence_code': row.evidence_code, 'case_id': str(row.case_id),
            'file_name': row.file_name, 'sha256': row.sha256, 'bytes': row.file_size_bytes,
            'uploaded_at': row.uploaded_at, 'uploaded_by_username': uploader}


def list_evidence(db: Session, case_id) -> list[dict]:
    if not db.get(Case, case_id):
        raise NotFound('Không tìm thấy hồ sơ')
    rows = (db.query(Evidence, User.username).outerjoin(User, Evidence.uploaded_by == User.user_id)
            .filter(Evidence.case_id == case_id).order_by(Evidence.uploaded_at, Evidence.evidence_id))
    return [public_evidence(e, username) for e, username in rows]


def upload_evidence(db: Session, case_id, upload, expected_sha256: str | None, user: User) -> dict:
    """`upload` is a file-like upload (FastAPI UploadFile): `.filename` and `.file`."""
    case = db.get(Case, case_id, with_for_update=True)
    if not case:
        raise NotFound('Không tìm thấy hồ sơ')
    if case.opened_by != user.user_id:
        raise Forbidden('Chỉ Analyst phụ trách vụ việc được tải bằng chứng')
    if case.status != 'INVESTIGATING':
        raise Conflict('Chỉ nhận bằng chứng trong giai đoạn điều tra')
    evidence_id = uuid7()
    path = evidence_root() / f'{evidence_id}.bin'
    digest, size = hashlib.sha256(), 0
    try:
        with path.open('xb') as f:
            for chunk in iter(lambda: upload.file.read(65536), b''):
                size += len(chunk)
                if size > settings.max_evidence_bytes:
                    raise PayloadTooLarge('Tệp vượt giới hạn kích thước cấu hình')
                digest.update(chunk)
                f.write(chunk)
        if not size:
            raise Invalid('Tệp bằng chứng rỗng')
        if expected_sha256 and expected_sha256.lower() != digest.hexdigest():
            raise Invalid('SHA-256 không khớp tệp tải lên')
        name = Path((upload.filename or 'evidence').replace('\\', '/')).name[:255]
        row = Evidence(evidence_id=evidence_id, case_id=case_id, uploaded_by=user.user_id,
                       file_name=name, storage_path=path.name, sha256=digest.hexdigest(), file_size_bytes=size)
        db.add(row)
        db.flush()
        db.add(CaseActivity(case_id=case_id, actor_id=user.user_id, activity_type='EVIDENCE_ATTACHED',
                            content=f'{row.evidence_code} · {name}; SHA-256={digest.hexdigest()}'))
        write_audit(db, user_id=user.user_id, action='UPLOAD_EVIDENCE', target_table='evidence',
                    target_id=str(evidence_id), target_code=row.evidence_code,
                    after_value={'case_code': case.case_code, 'sha256': digest.hexdigest(), 'bytes': size})
        db.commit()
        return public_evidence(row, user.username)
    except Exception:
        db.rollback()
        path.unlink(missing_ok=True)
        raise
    finally:
        upload.file.close()


def evidence_file(db: Session, evidence_id) -> tuple[Path, str]:
    row = db.get(Evidence, evidence_id)
    if not row:
        raise NotFound('Không tìm thấy bằng chứng')
    return verified_evidence_path(row), row.file_name
