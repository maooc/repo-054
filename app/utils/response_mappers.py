from typing import List, Optional
from sqlalchemy.orm import Session, joinedload

from app.models.models import CourseAssignment, Certificate, Employee, Course
from app.schemas.schemas import CourseAssignmentResponse, CertificateDetailResponse, CertificateResponse


def map_assignment_to_response(assignment: CourseAssignment) -> CourseAssignmentResponse:
    return CourseAssignmentResponse(
        id=assignment.id,
        employee_id=assignment.employee_id,
        course_id=assignment.course_id,
        status=assignment.status,
        assigned_at=assignment.assigned_at,
        started_at=assignment.started_at,
        completed_at=assignment.completed_at,
        course=assignment.course if assignment.course else None
    )


def map_assignments_to_response(assignments: List[CourseAssignment]) -> List[CourseAssignmentResponse]:
    return [map_assignment_to_response(assignment) for assignment in assignments]


def get_assignments_with_course(
    db: Session,
    employee_id: Optional[int] = None,
    course_id: Optional[int] = None
) -> List[CourseAssignment]:
    query = db.query(CourseAssignment).options(joinedload(CourseAssignment.course))
    if employee_id:
        query = query.filter(CourseAssignment.employee_id == employee_id)
    if course_id:
        query = query.filter(CourseAssignment.course_id == course_id)
    return query.all()


def map_certificate_to_response(certificate: Certificate) -> CertificateResponse:
    return CertificateResponse(
        id=certificate.id,
        certificate_no=certificate.certificate_no,
        employee_id=certificate.employee_id,
        course_id=certificate.course_id,
        assignment_id=certificate.assignment_id,
        issued_at=certificate.issued_at,
        score=certificate.score
    )


def map_certificates_to_response(certificates: List[Certificate]) -> List[CertificateResponse]:
    return [map_certificate_to_response(cert) for cert in certificates]


def map_certificate_to_detail_response(
    certificate: Certificate,
    employee: Optional[Employee] = None,
    course: Optional[Course] = None
) -> CertificateDetailResponse:
    return CertificateDetailResponse(
        id=certificate.id,
        certificate_no=certificate.certificate_no,
        employee_id=certificate.employee_id,
        course_id=certificate.course_id,
        assignment_id=certificate.assignment_id,
        issued_at=certificate.issued_at,
        score=certificate.score,
        employee_name=employee.name if employee else None,
        course_title=course.title if course else None
    )


def map_certificate_detail_from_relations(certificate: Certificate) -> CertificateDetailResponse:
    employee = getattr(certificate, 'employee', None)
    assignment = getattr(certificate, 'assignment', None)
    course = getattr(assignment, 'course', None) if assignment else None
    
    return CertificateDetailResponse(
        id=certificate.id,
        certificate_no=certificate.certificate_no,
        employee_id=certificate.employee_id,
        course_id=certificate.course_id,
        assignment_id=certificate.assignment_id,
        issued_at=certificate.issued_at,
        score=certificate.score,
        employee_name=employee.name if employee else None,
        course_title=course.title if course else None
    )


def get_certificates_with_details(
    db: Session,
    employee_id: Optional[int] = None,
    course_id: Optional[int] = None
) -> List[Certificate]:
    query = db.query(Certificate).options(
        joinedload(Certificate.employee),
        joinedload(Certificate.assignment).joinedload(CourseAssignment.course)
    )
    if employee_id:
        query = query.filter(Certificate.employee_id == employee_id)
    if course_id:
        query = query.filter(Certificate.course_id == course_id)
    return query.all()


def get_certificate_with_details(db: Session, certificate_id: int) -> Optional[Certificate]:
    return db.query(Certificate).options(
        joinedload(Certificate.employee),
        joinedload(Certificate.assignment).joinedload(CourseAssignment.course)
    ).filter(Certificate.id == certificate_id).first()


def map_certificate_list_to_detail_response(
    certificates: List[Certificate],
    db: Session
) -> List[CertificateDetailResponse]:
    if not certificates:
        return []
    
    employee_ids = {cert.employee_id for cert in certificates}
    course_ids = {cert.course_id for cert in certificates}
    
    employees = {e.id: e for e in db.query(Employee).filter(Employee.id.in_(employee_ids)).all()}
    courses = {c.id: c for c in db.query(Course).filter(Course.id.in_(course_ids)).all()}
    
    result = []
    for cert in certificates:
        employee = employees.get(cert.employee_id)
        course = courses.get(cert.course_id)
        result.append(map_certificate_to_detail_response(cert, employee, course))
    
    return result
