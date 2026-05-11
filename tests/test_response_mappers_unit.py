import pytest
from datetime import datetime
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.models.models import (
    Employee, Course, CourseAssignment, CourseAssignmentStatus,
    Certificate, User, UserRole
)
from app.utils.security import get_password_hash
from app.utils.response_mappers import (
    map_assignment_to_response,
    map_assignments_to_response,
    get_assignments_with_course,
    map_certificate_to_response,
    map_certificates_to_response,
    map_certificate_to_detail_response,
    map_certificate_detail_from_relations,
    map_certificate_list_to_detail_response,
    get_certificates_with_details,
    get_certificate_with_details
)
from app.schemas.schemas import (
    CourseAssignmentResponse,
    CertificateResponse,
    CertificateDetailResponse
)

SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="module")
def test_db():
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    
    user = User(
        username="test_user",
        password_hash=get_password_hash("test123"),
        role=UserRole.EMPLOYEE
    )
    db.add(user)
    db.flush()
    
    employee = Employee(
        user_id=user.id,
        name="测试员工",
        employee_no="TEST001",
        store_name="测试门店",
        position="测试岗位"
    )
    db.add(employee)
    
    course1 = Course(
        title="医药合规培训课程",
        description="这是一门关于医药连锁门店合规培训的课程",
        duration_minutes=60,
        passing_score=70,
        is_active=1
    )
    db.add(course1)
    
    course2 = Course(
        title="药品销售技巧课程",
        description="这是一门关于药品销售技巧的课程",
        duration_minutes=45,
        passing_score=60,
        is_active=1
    )
    db.add(course2)
    db.flush()
    
    assignment1 = CourseAssignment(
        employee_id=employee.id,
        course_id=course1.id,
        status=CourseAssignmentStatus.COMPLETED,
        assigned_at=datetime(2024, 1, 1, 10, 0, 0),
        started_at=datetime(2024, 1, 2, 10, 0, 0),
        completed_at=datetime(2024, 1, 3, 10, 0, 0)
    )
    db.add(assignment1)
    
    assignment2 = CourseAssignment(
        employee_id=employee.id,
        course_id=course2.id,
        status=CourseAssignmentStatus.ASSIGNED,
        assigned_at=datetime(2024, 1, 1, 11, 0, 0)
    )
    db.add(assignment2)
    db.flush()
    
    certificate1 = Certificate(
        certificate_no="CERT-TEST-001",
        employee_id=employee.id,
        course_id=course1.id,
        assignment_id=assignment1.id,
        issued_at=datetime(2024, 1, 3, 11, 0, 0),
        score=85.5
    )
    db.add(certificate1)
    
    db.commit()
    
    yield db
    
    db.close()
    Base.metadata.drop_all(bind=engine)


def test_map_assignment_to_response_with_complete_data(test_db):
    assignment = test_db.query(CourseAssignment).filter(
        CourseAssignment.status == CourseAssignmentStatus.COMPLETED
    ).first()
    
    response = map_assignment_to_response(assignment)
    
    assert isinstance(response, CourseAssignmentResponse)
    assert response.id == assignment.id
    assert response.employee_id == assignment.employee_id
    assert response.course_id == assignment.course_id
    assert response.status == CourseAssignmentStatus.COMPLETED
    assert response.assigned_at == datetime(2024, 1, 1, 10, 0, 0)
    assert response.started_at == datetime(2024, 1, 2, 10, 0, 0)
    assert response.completed_at == datetime(2024, 1, 3, 10, 0, 0)
    
    assert response.course is not None
    assert response.course.id == assignment.course.id
    assert response.course.title == "医药合规培训课程"


def test_map_assignment_to_response_with_incomplete_data(test_db):
    assignment = test_db.query(CourseAssignment).filter(
        CourseAssignment.status == CourseAssignmentStatus.ASSIGNED
    ).first()
    
    response = map_assignment_to_response(assignment)
    
    assert isinstance(response, CourseAssignmentResponse)
    assert response.id == assignment.id
    assert response.status == CourseAssignmentStatus.ASSIGNED
    assert response.started_at is None
    assert response.completed_at is None
    
    assert response.course is not None
    assert response.course.title == "药品销售技巧课程"


def test_map_assignments_to_response(test_db):
    assignments = test_db.query(CourseAssignment).all()
    
    responses = map_assignments_to_response(assignments)
    
    assert len(responses) == 2
    assert all(isinstance(r, CourseAssignmentResponse) for r in responses)
    
    statuses = [r.status for r in responses]
    assert CourseAssignmentStatus.COMPLETED in statuses
    assert CourseAssignmentStatus.ASSIGNED in statuses


def test_map_certificate_to_response(test_db):
    certificate = test_db.query(Certificate).first()
    
    response = map_certificate_to_response(certificate)
    
    assert isinstance(response, CertificateResponse)
    assert response.id == certificate.id
    assert response.certificate_no == "CERT-TEST-001"
    assert response.employee_id == certificate.employee_id
    assert response.course_id == certificate.course_id
    assert response.assignment_id == certificate.assignment_id
    assert response.issued_at == datetime(2024, 1, 3, 11, 0, 0)
    assert response.score == 85.5


def test_map_certificates_to_response(test_db):
    certificates = test_db.query(Certificate).all()
    
    responses = map_certificates_to_response(certificates)
    
    assert len(responses) == 1
    assert isinstance(responses[0], CertificateResponse)


def test_map_certificate_to_detail_response(test_db):
    certificate = test_db.query(Certificate).first()
    employee = test_db.query(Employee).filter(Employee.id == certificate.employee_id).first()
    course = test_db.query(Course).filter(Course.id == certificate.course_id).first()
    
    response = map_certificate_to_detail_response(certificate, employee, course)
    
    assert isinstance(response, CertificateDetailResponse)
    assert response.id == certificate.id
    assert response.certificate_no == "CERT-TEST-001"
    assert response.employee_name == "测试员工"
    assert response.course_title == "医药合规培训课程"
    assert response.score == 85.5


def test_map_certificate_to_detail_response_with_none_relations(test_db):
    certificate = test_db.query(Certificate).first()
    
    response = map_certificate_to_detail_response(certificate, None, None)
    
    assert isinstance(response, CertificateDetailResponse)
    assert response.employee_name is None
    assert response.course_title is None


def test_map_certificate_list_to_detail_response(test_db):
    certificates = test_db.query(Certificate).all()
    
    responses = map_certificate_list_to_detail_response(certificates, test_db)
    
    assert len(responses) == 1
    assert isinstance(responses[0], CertificateDetailResponse)
    assert responses[0].employee_name == "测试员工"
    assert responses[0].course_title == "医药合规培训课程"


def test_map_certificate_list_to_detail_response_empty_list(test_db):
    responses = map_certificate_list_to_detail_response([], test_db)
    
    assert isinstance(responses, list)
    assert len(responses) == 0


def test_assignment_response_field_completeness(test_db):
    assignment = test_db.query(CourseAssignment).first()
    response = map_assignment_to_response(assignment)
    
    expected_fields = {
        'id', 'employee_id', 'course_id', 'status',
        'assigned_at', 'started_at', 'completed_at', 'course'
    }
    actual_fields = set(response.model_dump().keys())
    
    assert expected_fields == actual_fields


def test_certificate_detail_response_field_completeness(test_db):
    certificate = test_db.query(Certificate).first()
    employee = test_db.query(Employee).filter(Employee.id == certificate.employee_id).first()
    course = test_db.query(Course).filter(Course.id == certificate.course_id).first()
    
    response = map_certificate_to_detail_response(certificate, employee, course)
    
    expected_fields = {
        'id', 'certificate_no', 'employee_id', 'course_id',
        'assignment_id', 'issued_at', 'score', 'employee_name', 'course_title'
    }
    actual_fields = set(response.model_dump().keys())
    
    assert expected_fields == actual_fields


def test_response_immutability(test_db):
    assignment = test_db.query(CourseAssignment).first()
    
    response1 = map_assignment_to_response(assignment)
    response2 = map_assignment_to_response(assignment)
    
    assert response1 == response2
    assert response1.model_dump() == response2.model_dump()


def test_certificate_response_vs_detail_response(test_db):
    certificate = test_db.query(Certificate).first()
    employee = test_db.query(Employee).filter(Employee.id == certificate.employee_id).first()
    course = test_db.query(Course).filter(Course.id == certificate.course_id).first()
    
    basic_response = map_certificate_to_response(certificate)
    detail_response = map_certificate_to_detail_response(certificate, employee, course)
    
    basic_fields = set(basic_response.model_dump().keys())
    detail_fields = set(detail_response.model_dump().keys())
    
    assert 'employee_name' not in basic_fields
    assert 'course_title' not in basic_fields
    assert 'employee_name' in detail_fields
    assert 'course_title' in detail_fields
    assert basic_fields.issubset(detail_fields)


def test_map_certificate_detail_from_relations(test_db):
    certificate = get_certificate_with_details(test_db, 1)
    
    assert certificate is not None
    assert certificate.employee is not None
    assert certificate.assignment is not None
    assert certificate.assignment.course is not None
    
    response = map_certificate_detail_from_relations(certificate)
    
    assert isinstance(response, CertificateDetailResponse)
    assert response.id == certificate.id
    assert response.certificate_no == "CERT-TEST-001"
    assert response.employee_name == "测试员工"
    assert response.course_title == "医药合规培训课程"
    assert response.score == 85.5


def test_map_certificate_detail_from_relations_equivalence(test_db):
    certificate = get_certificate_with_details(test_db, 1)
    employee = test_db.query(Employee).filter(Employee.id == certificate.employee_id).first()
    course = test_db.query(Course).filter(Course.id == certificate.course_id).first()
    
    response_from_relations = map_certificate_detail_from_relations(certificate)
    response_from_explicit = map_certificate_to_detail_response(certificate, employee, course)
    
    assert response_from_relations.model_dump() == response_from_explicit.model_dump()


def test_get_certificates_with_details_joinedload(test_db):
    certificates = get_certificates_with_details(test_db)
    
    assert len(certificates) == 1
    
    certificate = certificates[0]
    assert certificate.employee is not None
    assert certificate.assignment is not None
    assert certificate.assignment.course is not None
    
    response = map_certificate_detail_from_relations(certificate)
    assert response.employee_name == "测试员工"
    assert response.course_title == "医药合规培训课程"


def test_get_certificate_with_details_not_found(test_db):
    certificate = get_certificate_with_details(test_db, 99999)
    assert certificate is None


def test_get_certificates_with_details_filter_by_employee(test_db):
    certificates = get_certificates_with_details(test_db, employee_id=1)
    assert len(certificates) == 1
    
    certificates = get_certificates_with_details(test_db, employee_id=999)
    assert len(certificates) == 0


def test_get_certificates_with_details_filter_by_course(test_db):
    certificates = get_certificates_with_details(test_db, course_id=1)
    assert len(certificates) == 1
    
    certificates = get_certificates_with_details(test_db, course_id=999)
    assert len(certificates) == 0
