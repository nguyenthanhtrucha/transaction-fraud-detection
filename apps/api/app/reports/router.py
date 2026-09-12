"""HTTP routes for STR/SAR reports."""
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.identity.permissions import require_roles
from app.reports import service
from app.reports.schemas import ReportAction, ReportCreate, ReportEdit

router = APIRouter(prefix='/reports', tags=['STR/SAR'])
CONSOLE_ROLES = ('ANALYST', 'COMPLIANCE_OFFICER', 'ADMIN')


@router.get('')
def list_reports(case_id: UUID | None = None, limit: int = Query(50, ge=1, le=200),
                 offset: int = Query(0, ge=0), db: Session = Depends(get_db),
                 user=Depends(require_roles(*CONSOLE_ROLES))):
    return service.list_reports(db, case_id=case_id, limit=limit, offset=offset)


@router.post('', status_code=201)
def create_report(payload: ReportCreate, db: Session = Depends(get_db), user=Depends(require_roles('ANALYST'))):
    return service.create_report(db, payload.case_id, payload.narrative, user)


@router.get('/{report_id}')
def get_report(report_id: UUID, db: Session = Depends(get_db), user=Depends(require_roles(*CONSOLE_ROLES))):
    return service.get_report(db, report_id)


@router.patch('/{report_id}')
def edit_report(report_id: UUID, payload: ReportEdit, db: Session = Depends(get_db),
                user=Depends(require_roles('ANALYST'))):
    return service.edit_report(db, report_id, payload.expected_version, payload.narrative, user)


@router.post('/{report_id}/submit')
def submit_report(report_id: UUID, payload: ReportAction, db: Session = Depends(get_db),
                  user=Depends(require_roles('ANALYST'))):
    return service.submit_report(db, report_id, payload.expected_version, user)


@router.post('/{report_id}/approve')
def approve_report(report_id: UUID, payload: ReportAction, db: Session = Depends(get_db),
                   user=Depends(require_roles('COMPLIANCE_OFFICER'))):
    return service.approve_report(db, report_id, payload.expected_version, user)


@router.post('/{report_id}/return')
def return_report(report_id: UUID, payload: ReportAction, db: Session = Depends(get_db),
                  user=Depends(require_roles('COMPLIANCE_OFFICER'))):
    return service.return_report(db, report_id, payload.expected_version, payload.reason, user)


@router.get('/{report_id}/pdf')
def export_report(report_id: UUID, db: Session = Depends(get_db), user=Depends(require_roles(*CONSOLE_ROLES))):
    data, report_code = service.export_pdf(db, report_id, user)
    return Response(data, media_type='application/pdf',
                    headers={'Content-Disposition': f'attachment; filename="{report_code}.pdf"'})
