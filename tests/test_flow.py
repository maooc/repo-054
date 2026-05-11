import pytest
from httpx import AsyncClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.database import Base, get_db
from app.main import app
from app.models.models import User, Employee, UserRole
from app.utils.security import get_password_hash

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
        username="test_admin",
        password_hash=get_password_hash("test123"),
        role=UserRole.TRAINING_ADMIN
    )
    db.add(admin_user)
    
    auditor_user = User(
        username="test_auditor",
        password_hash=get_password_hash("test123"),
        role=UserRole.AUDITOR
    )
    db.add(auditor_user)
    
    employee_user = User(
        username="test_employee",
        password_hash=get_password_hash("test123"),
        role=UserRole.EMPLOYEE
    )
    db.add(employee_user)
    db.flush()
    
    employee = Employee(
        user_id=employee_user.id,
        name="测试员工",
        employee_no="TEST001",
        store_name="测试门店",
        position="测试岗位"
    )
    db.add(employee)
    
    db.commit()
    db.close()
    
    yield
    
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="module")
async def admin_token(test_db):
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/auth/login",
            data={"username": "test_admin", "password": "test123"}
        )
        return response.json()["access_token"]


@pytest.fixture(scope="module")
async def employee_token(test_db):
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/auth/login",
            data={"username": "test_employee", "password": "test123"}
        )
        return response.json()["access_token"]


@pytest.fixture(scope="module")
async def auditor_token(test_db):
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/auth/login",
            data={"username": "test_auditor", "password": "test123"}
        )
        return response.json()["access_token"]


@pytest.mark.asyncio
async def test_admin_create_course(admin_token):
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/courses/",
            json={
                "title": "医药合规培训课程",
                "description": "这是一门关于医药连锁门店合规培训的课程",
                "duration_minutes": 60,
                "passing_score": 70,
                "is_active": 1
            },
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert response.status_code == 201
        data = response.json()
        assert data["title"] == "医药合规培训课程"
        return data["id"]


@pytest.mark.asyncio
async def test_admin_create_questions(admin_token):
    course_id = await test_admin_create_course(admin_token)
    
    async with AsyncClient(app=app, base_url="http://test") as client:
        questions = [
            {
                "course_id": course_id,
                "content": "药品零售企业的法定代表人、企业负责人应当具备什么条件？",
                "question_type": "single_choice",
                "options": '{"A": "执业药师资格", "B": "药师资格", "C": "医师资格", "D": "无需资格"}',
                "correct_answer": "A",
                "score": 10
            },
            {
                "course_id": course_id,
                "content": "处方药品的销售记录应当保存至少多少年？",
                "question_type": "single_choice",
                "options": '{"A": "1年", "B": "2年", "C": "3年", "D": "5年"}',
                "correct_answer": "D",
                "score": 10
            },
            {
                "course_id": course_id,
                "content": "药品陈列时，处方药与非处方药应当如何摆放？",
                "question_type": "single_choice",
                "options": '{"A": "可以混放", "B": "应当分柜摆放", "C": "处方药在前", "D": "非处方药在前"}',
                "correct_answer": "B",
                "score": 10
            }
        ]
        
        for q in questions:
            response = await client.post(
                "/api/v1/questions/",
                json=q,
                headers={"Authorization": f"Bearer {admin_token}"}
            )
            assert response.status_code == 201
        
        return course_id


@pytest.mark.asyncio
async def test_assign_course_to_employee(admin_token):
    course_id = await test_admin_create_questions(admin_token)
    
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get(
            "/api/v1/assignments/",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        response = await client.post(
            "/api/v1/assignments/",
            json={"employee_id": 1, "course_id": course_id},
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert response.status_code == 201
        data = response.json()
        assert data["employee_id"] == 1
        assert data["course_id"] == course_id
        assert data["status"] == "assigned"
        return data["id"]


@pytest.mark.asyncio
async def test_employee_complete_learning(employee_token, admin_token):
    assignment_id = await test_assign_course_to_employee(admin_token)
    
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.post(
            f"/api/v1/assignments/complete/{assignment_id}",
            headers={"Authorization": f"Bearer {employee_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "completed"
        return assignment_id


@pytest.mark.asyncio
async def test_employee_take_exam(employee_token, admin_token):
    assignment_id = await test_employee_complete_learning(employee_token, admin_token)
    
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.post(
            f"/api/v1/exams/start/{assignment_id}",
            headers={"Authorization": f"Bearer {employee_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "in_progress"
        return assignment_id


@pytest.mark.asyncio
async def test_employee_submit_exam(employee_token, admin_token):
    assignment_id = await test_employee_take_exam(employee_token, admin_token)
    
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/exams/submit",
            json={
                "assignment_id": assignment_id,
                "answers": [
                    {"question_id": 1, "answer": "A"},
                    {"question_id": 2, "answer": "D"},
                    {"question_id": 3, "answer": "B"}
                ]
            },
            headers={"Authorization": f"Bearer {employee_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "submitted"
        assert data["is_passed"] == 1
        return assignment_id


@pytest.mark.asyncio
async def test_duplicate_submit_idempotent(employee_token, admin_token):
    assignment_id = await test_employee_submit_exam(employee_token, admin_token)
    
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/exams/submit",
            json={
                "assignment_id": assignment_id,
                "answers": [
                    {"question_id": 1, "answer": "B"},
                    {"question_id": 2, "answer": "C"},
                    {"question_id": 3, "answer": "A"}
                ]
            },
            headers={"Authorization": f"Bearer {employee_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["is_passed"] == 1
        assert data["score"] == 100.0


@pytest.mark.asyncio
async def test_employee_get_certificates(employee_token, admin_token):
    await test_employee_submit_exam(employee_token, admin_token)
    
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get(
            "/api/v1/certificates/my",
            headers={"Authorization": f"Bearer {employee_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data) >= 1


@pytest.mark.asyncio
async def test_auditor_can_view_but_not_create(auditor_token, admin_token):
    course_id = await test_admin_create_course(admin_token)
    
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get(
            "/api/v1/courses/",
            headers={"Authorization": f"Bearer {auditor_token}"}
        )
        assert response.status_code == 200
        
        response = await client.post(
            "/api/v1/courses/",
            json={
                "title": "测试课程",
                "description": "测试描述",
                "duration_minutes": 60,
                "passing_score": 70,
                "is_active": 1
            },
            headers={"Authorization": f"Bearer {auditor_token}"}
        )
        assert response.status_code == 403
