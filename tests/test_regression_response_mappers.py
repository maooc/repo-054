import pytest
from httpx import AsyncClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.database import Base, get_db
from app.main import app
from app.models.models import (
    User, Employee, UserRole, Course, CourseAssignment, 
    CourseAssignmentStatus, Certificate
)
from app.utils.security import get_password_hash
from datetime import datetime

SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(scope="module")
def test_db():
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    
    admin_user = User(
        username="regression_admin",
        password_hash=get_password_hash("test123"),
        role=UserRole.TRAINING_ADMIN
    )
    db.add(admin_user)
    
    auditor_user = User(
        username="regression_auditor",
        password_hash=get_password_hash("test123"),
        role=UserRole.AUDITOR
    )
    db.add(auditor_user)
    
    employee1_user = User(
        username="regression_emp1",
        password_hash=get_password_hash("test123"),
        role=UserRole.EMPLOYEE
    )
    db.add(employee1_user)
    
    employee2_user = User(
        username="regression_emp2",
        password_hash=get_password_hash("test123"),
        role=UserRole.EMPLOYEE
    )
    db.add(employee2_user)
    db.flush()
    
    employee1 = Employee(
        user_id=employee1_user.id,
        name="员工张三",
        employee_no="REG001",
        store_name="测试门店A",
        position="测试岗位A"
    )
    db.add(employee1)
    
    employee2 = Employee(
        user_id=employee2_user.id,
        name="员工李四",
        employee_no="REG002",
        store_name="测试门店B",
        position="测试岗位B"
    )
    db.add(employee2)
    db.flush()
    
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
        employee_id=employee1.id,
        course_id=course1.id,
        status=CourseAssignmentStatus.COMPLETED,
        assigned_at=datetime.utcnow(),
        started_at=datetime.utcnow(),
        completed_at=datetime.utcnow()
    )
    db.add(assignment1)
    
    assignment2 = CourseAssignment(
        employee_id=employee1.id,
        course_id=course2.id,
        status=CourseAssignmentStatus.ASSIGNED,
        assigned_at=datetime.utcnow()
    )
    db.add(assignment2)
    
    assignment3 = CourseAssignment(
        employee_id=employee2.id,
        course_id=course1.id,
        status=CourseAssignmentStatus.LEARNING,
        assigned_at=datetime.utcnow(),
        started_at=datetime.utcnow()
    )
    db.add(assignment3)
    db.flush()
    
    certificate1 = Certificate(
        certificate_no="CERT-REG-001",
        employee_id=employee1.id,
        course_id=course1.id,
        assignment_id=assignment1.id,
        issued_at=datetime.utcnow(),
        score=85.0
    )
    db.add(certificate1)
    
    certificate2 = Certificate(
        certificate_no="CERT-REG-002",
        employee_id=employee2.id,
        course_id=course1.id,
        assignment_id=assignment3.id,
        issued_at=datetime.utcnow(),
        score=90.0
    )
    db.add(certificate2)
    
    db.commit()
    db.close()
    
    yield
    
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="module")
async def admin_token(test_db):
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/auth/login",
            data={"username": "regression_admin", "password": "test123"}
        )
        return response.json()["access_token"]


@pytest.fixture(scope="module")
async def employee1_token(test_db):
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/auth/login",
            data={"username": "regression_emp1", "password": "test123"}
        )
        return response.json()["access_token"]


@pytest.fixture(scope="module")
async def auditor_token(test_db):
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/auth/login",
            data={"username": "regression_auditor", "password": "test123"}
        )
        return response.json()["access_token"]


@pytest.mark.asyncio
async def test_assignments_list_response_structure(admin_token):
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get(
            "/api/v1/assignments/",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        assert isinstance(data, list)
        assert len(data) >= 3
        
        for assignment in data:
            assert "id" in assignment
            assert "employee_id" in assignment
            assert "course_id" in assignment
            assert "status" in assignment
            assert "assigned_at" in assignment
            assert "started_at" in assignment
            assert "completed_at" in assignment
            assert "course" in assignment
            
            if assignment["course"] is not None:
                assert "id" in assignment["course"]
                assert "title" in assignment["course"]
                assert "description" in assignment["course"]
                assert "duration_minutes" in assignment["course"]
                assert "passing_score" in assignment["course"]
                assert "is_active" in assignment["course"]
                assert "created_at" in assignment["course"]
                assert "updated_at" in assignment["course"]


@pytest.mark.asyncio
async def test_assignments_filter_by_employee(admin_token):
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get(
            "/api/v1/assignments/",
            params={"employee_id": 1},
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        for assignment in data:
            assert assignment["employee_id"] == 1


@pytest.mark.asyncio
async def test_assignments_filter_by_course(admin_token):
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get(
            "/api/v1/assignments/",
            params={"course_id": 1},
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        for assignment in data:
            assert assignment["course_id"] == 1


@pytest.mark.asyncio
async def test_my_assignments_list(employee1_token):
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get(
            "/api/v1/assignments/my",
            headers={"Authorization": f"Bearer {employee1_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        assert isinstance(data, list)
        assert len(data) == 2
        
        statuses = [a["status"] for a in data]
        assert "completed" in statuses
        assert "assigned" in statuses
        
        for assignment in data:
            assert "id" in assignment
            assert "employee_id" in assignment
            assert "course_id" in assignment
            assert "status" in assignment
            assert "assigned_at" in assignment
            assert "course" in assignment


@pytest.mark.asyncio
async def test_auditor_can_view_assignments(auditor_token):
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get(
            "/api/v1/assignments/",
            headers={"Authorization": f"Bearer {auditor_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 3


@pytest.mark.asyncio
async def test_certificates_list_response_structure(admin_token):
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get(
            "/api/v1/certificates/",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        assert isinstance(data, list)
        assert len(data) == 2
        
        for cert in data:
            assert "id" in cert
            assert "certificate_no" in cert
            assert "employee_id" in cert
            assert "course_id" in cert
            assert "assignment_id" in cert
            assert "issued_at" in cert
            assert "score" in cert
            assert "employee_name" in cert
            assert "course_title" in cert
            
            assert cert["employee_name"] is not None
            assert cert["course_title"] is not None


@pytest.mark.asyncio
async def test_certificates_filter_by_employee(admin_token):
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get(
            "/api/v1/certificates/",
            params={"employee_id": 1},
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        assert len(data) == 1
        assert data[0]["employee_id"] == 1
        assert data[0]["employee_name"] == "员工张三"


@pytest.mark.asyncio
async def test_certificates_filter_by_course(admin_token):
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get(
            "/api/v1/certificates/",
            params={"course_id": 1},
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        assert len(data) == 2
        for cert in data:
            assert cert["course_id"] == 1
            assert cert["course_title"] == "医药合规培训课程"


@pytest.mark.asyncio
async def test_certificate_detail_response(admin_token):
    async with AsyncClient(app=app, base_url="http://test") as client:
        list_response = await client.get(
            "/api/v1/certificates/",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        certificates = list_response.json()
        cert_id = certificates[0]["id"]
        
        detail_response = await client.get(
            f"/api/v1/certificates/{cert_id}",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert detail_response.status_code == 200
        cert_detail = detail_response.json()
        
        assert cert_detail["id"] == cert_id
        assert "certificate_no" in cert_detail
        assert "employee_id" in cert_detail
        assert "course_id" in cert_detail
        assert "assignment_id" in cert_detail
        assert "issued_at" in cert_detail
        assert "score" in cert_detail
        assert "employee_name" in cert_detail
        assert "course_title" in cert_detail
        
        assert cert_detail["employee_name"] is not None
        assert cert_detail["course_title"] is not None


@pytest.mark.asyncio
async def test_my_certificates_list(employee1_token):
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get(
            "/api/v1/certificates/my",
            headers={"Authorization": f"Bearer {employee1_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        assert isinstance(data, list)
        assert len(data) == 1
        
        cert = data[0]
        assert "id" in cert
        assert "certificate_no" in cert
        assert "employee_id" in cert
        assert "course_id" in cert
        assert "assignment_id" in cert
        assert "issued_at" in cert
        assert "score" in cert
        assert "employee_name" not in cert
        assert "course_title" not in cert


@pytest.mark.asyncio
async def test_auditor_can_view_certificates(auditor_token):
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get(
            "/api/v1/certificates/",
            headers={"Authorization": f"Bearer {auditor_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 2


@pytest.mark.asyncio
async def test_certificate_not_found(admin_token):
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get(
            "/api/v1/certificates/99999",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert response.status_code == 404
        data = response.json()
        assert "证书不存在" in data["detail"]


@pytest.mark.asyncio
async def test_employee_cannot_access_other_certificate(employee1_token, admin_token):
    async with AsyncClient(app=app, base_url="http://test") as client:
        list_response = await client.get(
            "/api/v1/certificates/",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        certificates = list_response.json()
        
        other_employee_cert = [c for c in certificates if c["employee_id"] == 2][0]
        
        response = await client.get(
            f"/api/v1/certificates/{other_employee_cert['id']}",
            headers={"Authorization": f"Bearer {employee1_token}"}
        )
        assert response.status_code == 403
        data = response.json()
        assert "权限不足" in data["detail"]


@pytest.mark.asyncio
async def test_employee_can_access_own_certificate(employee1_token, admin_token):
    async with AsyncClient(app=app, base_url="http://test") as client:
        list_response = await client.get(
            "/api/v1/certificates/",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        certificates = list_response.json()
        
        own_cert = [c for c in certificates if c["employee_id"] == 1][0]
        
        response = await client.get(
            f"/api/v1/certificates/{own_cert['id']}",
            headers={"Authorization": f"Bearer {employee1_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == own_cert["id"]
        assert data["employee_name"] == "员工张三"
