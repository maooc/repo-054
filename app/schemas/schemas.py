from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from app.models.models import UserRole, CourseAssignmentStatus, ExamAttemptStatus, QuestionType


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TokenPayload(BaseModel):
    sub: Optional[int] = None


class UserBase(BaseModel):
    username: str = Field(..., min_length=2, max_length=50)


class UserCreate(UserBase):
    password: str = Field(..., min_length=6)
    role: UserRole


class UserResponse(UserBase):
    id: int
    role: UserRole
    created_at: datetime

    class Config:
        from_attributes = True


class EmployeeBase(BaseModel):
    name: str = Field(..., max_length=100)
    employee_no: str = Field(..., max_length=50)
    store_name: str = Field(..., max_length=100)
    position: Optional[str] = Field(None, max_length=100)


class EmployeeCreate(EmployeeBase):
    username: str = Field(..., min_length=2, max_length=50)
    password: str = Field(..., min_length=6)


class EmployeeResponse(EmployeeBase):
    id: int
    user_id: int
    created_at: datetime

    class Config:
        from_attributes = True


class CourseBase(BaseModel):
    title: str = Field(..., max_length=200)
    description: Optional[str] = None
    duration_minutes: int = Field(default=60, ge=1)
    passing_score: int = Field(default=70, ge=0, le=100)
    is_active: int = Field(default=1)


class CourseCreate(CourseBase):
    pass


class CourseResponse(CourseBase):
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class QuestionBase(BaseModel):
    course_id: int
    content: str
    question_type: QuestionType = QuestionType.SINGLE_CHOICE
    options: str
    correct_answer: str
    score: int = Field(default=10, ge=1)


class QuestionCreate(QuestionBase):
    pass


class QuestionResponse(QuestionBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


class QuestionExamResponse(BaseModel):
    id: int
    content: str
    question_type: QuestionType
    options: str
    score: int

    class Config:
        from_attributes = True


class CourseAssignmentBase(BaseModel):
    employee_id: int
    course_id: int


class CourseAssignmentCreate(CourseAssignmentBase):
    pass


class CourseAssignmentResponse(BaseModel):
    id: int
    employee_id: int
    course_id: int
    status: CourseAssignmentStatus
    assigned_at: datetime
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    course: Optional[CourseResponse] = None

    class Config:
        from_attributes = True


class ExamAnswer(BaseModel):
    question_id: int
    answer: str


class ExamSubmitRequest(BaseModel):
    assignment_id: int
    answers: List[ExamAnswer]


class ExamAttemptResponse(BaseModel):
    id: int
    assignment_id: int
    status: ExamAttemptStatus
    started_at: datetime
    submitted_at: Optional[datetime]
    score: Optional[float]
    total_score: Optional[int]
    is_passed: Optional[int]

    class Config:
        from_attributes = True


class CertificateResponse(BaseModel):
    id: int
    certificate_no: str
    employee_id: int
    course_id: int
    assignment_id: int
    issued_at: datetime
    score: float

    class Config:
        from_attributes = True


class CertificateDetailResponse(CertificateResponse):
    employee_name: Optional[str] = None
    course_title: Optional[str] = None

    class Config:
        from_attributes = True


class MessageResponse(BaseModel):
    message: str
