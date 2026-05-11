from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.models import (
    User, UserRole, Employee, Certificate
)
from app.schemas.schemas import CertificateResponse, CertificateDetailResponse
from app.utils.auth_deps import require_role
from app.utils.response_mappers import (
    map_certificate_list_to_detail_response,
    map_certificate_detail_from_relations,
    get_certificates_with_details,
    get_certificate_with_details
)

router = APIRouter(prefix="/certificates", tags=["证书管理"])


@router.get("/my", response_model=List[CertificateResponse])
def get_my_certificates(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role([UserRole.EMPLOYEE]))
):
    employee = db.query(Employee).filter(Employee.user_id == current_user.id).first()
    if not employee:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="员工信息不存在"
        )
    
    certificates = db.query(Certificate).filter(
        Certificate.employee_id == employee.id
    ).all()
    
    return certificates


@router.get("/", response_model=List[CertificateDetailResponse])
def get_all_certificates(
    employee_id: int = None,
    course_id: int = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role([UserRole.TRAINING_ADMIN, UserRole.AUDITOR]))
):
    certificates = get_certificates_with_details(db, employee_id=employee_id, course_id=course_id)
    return map_certificate_list_to_detail_response(certificates, db)


@router.get("/{certificate_id}", response_model=CertificateDetailResponse)
def get_certificate(
    certificate_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role([UserRole.TRAINING_ADMIN, UserRole.EMPLOYEE, UserRole.AUDITOR]))
):
    certificate = get_certificate_with_details(db, certificate_id)
    if not certificate:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="证书不存在"
        )
    
    if current_user.role == UserRole.EMPLOYEE:
        employee = db.query(Employee).filter(Employee.user_id == current_user.id).first()
        if not employee or certificate.employee_id != employee.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="权限不足"
            )
    
    return map_certificate_detail_from_relations(certificate)
