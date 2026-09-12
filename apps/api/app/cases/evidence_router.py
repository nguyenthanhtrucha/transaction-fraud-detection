"""HTTP routes for case evidence upload, listing and verified download."""
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.cases import evidence
from app.db.session import get_db
from app.identity.permissions import require_roles

router = APIRouter(tags=['evidence'])
CONSOLE_ROLES = ('ANALYST', 'COMPLIANCE_OFFICER', 'ADMIN')


@router.get('/cases/{case_id}/evidence')
def list_evidence(case_id: UUID, db: Session = Depends(get_db), user=Depends(require_roles(*CONSOLE_ROLES))):
    return evidence.list_evidence(db, case_id)


@router.post('/cases/{case_id}/evidence', status_code=201)
def upload_evidence(case_id: UUID, file: UploadFile = File(...), expected_sha256: str | None = Form(None),
                    db: Session = Depends(get_db), user=Depends(require_roles('ANALYST'))):
    return evidence.upload_evidence(db, case_id, file, expected_sha256, user)


@router.get('/evidence/{evidence_id}/download')
def download_evidence(evidence_id: UUID, db: Session = Depends(get_db),
                      user=Depends(require_roles(*CONSOLE_ROLES))):
    path, file_name = evidence.evidence_file(db, evidence_id)
    return FileResponse(path, media_type='application/octet-stream', filename=file_name)
