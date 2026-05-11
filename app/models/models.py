from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Float, UniqueConstraint
from sqlalchemy.orm import relationship
from datetime import datetime
import enum

from app.database import Base


class UserRole(str, enum.Enum):
    TRAINING_ADMIN = "training_admin"
    EMPLOYEE = "employee"
    AUDITOR = "auditor"


class CourseAssignmentStatus(str, enum.Enum):
    ASSIGNED = "assigned"
    LEARNING = "learning"
    COMPLETED = "completed"
    PASSED = "passed"
    FAILED = "failed"


class ExamAttemptStatus(str, enum.Enum):
    IN_PROGRESS = "in_progress"
    SUBMITTED = "submitted"


class QuestionType(str, enum.Enum):
    SINGLE_CHOICE = "single_choice"
    MULTIPLE_CHOICE = "multiple_choice"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(50), nullable=False, default=UserRole.EMPLOYEE.value)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    employee = relationship("Employee", back_populates="user", uselist=False)


class Employee(Base):
    __tablename__ = "employees"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    name = Column(String(100), nullable=False)
    employee_no = Column(String(50), unique=True, index=True, nullable=False)
    store_name = Column(String(100), nullable=False)
    position = Column(String(100))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", back_populates="employee")
    course_assignments = relationship("CourseAssignment", back_populates="employee")
    certificates = relationship("Certificate", back_populates="employee")


class Course(Base):
    __tablename__ = "courses"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    description = Column(Text)
    duration_minutes = Column(Integer, default=60)
    passing_score = Column(Integer, default=70)
    is_active = Column(Integer, default=1)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    questions = relationship("Question", back_populates="course")
    course_assignments = relationship("CourseAssignment", back_populates="course")


class CourseAssignment(Base):
    __tablename__ = "course_assignments"

    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False)
    course_id = Column(Integer, ForeignKey("courses.id"), nullable=False)
    status = Column(String(50), nullable=True, default=CourseAssignmentStatus.ASSIGNED.value)
    assigned_at = Column(DateTime, default=datetime.utcnow)
    started_at = Column(DateTime)
    completed_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    employee = relationship("Employee", back_populates="course_assignments")
    course = relationship("Course", back_populates="course_assignments")
    exam_attempt = relationship("ExamAttempt", back_populates="assignment", uselist=False)
    certificate = relationship("Certificate", back_populates="assignment", uselist=False)

    __table_args__ = (
        UniqueConstraint('employee_id', 'course_id', name='_employee_course_uc'),
    )


class Question(Base):
    __tablename__ = "questions"

    id = Column(Integer, primary_key=True, index=True)
    course_id = Column(Integer, ForeignKey("courses.id"), nullable=False)
    content = Column(Text, nullable=False)
    question_type = Column(String(50), nullable=True, default=QuestionType.SINGLE_CHOICE.value)
    options = Column(Text, nullable=False)
    correct_answer = Column(Text, nullable=False)
    score = Column(Integer, default=10)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    course = relationship("Course", back_populates="questions")


class ExamAttempt(Base):
    __tablename__ = "exam_attempts"

    id = Column(Integer, primary_key=True, index=True)
    assignment_id = Column(Integer, ForeignKey("course_assignments.id"), unique=True, nullable=False)
    status = Column(String(50), nullable=True, default=ExamAttemptStatus.IN_PROGRESS.value)
    started_at = Column(DateTime, default=datetime.utcnow)
    submitted_at = Column(DateTime)
    answers = Column(Text)
    score = Column(Float)
    total_score = Column(Integer)
    is_passed = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    assignment = relationship("CourseAssignment", back_populates="exam_attempt")


class Certificate(Base):
    __tablename__ = "certificates"

    id = Column(Integer, primary_key=True, index=True)
    certificate_no = Column(String(50), unique=True, index=True, nullable=False)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False)
    course_id = Column(Integer, ForeignKey("courses.id"), nullable=False)
    assignment_id = Column(Integer, ForeignKey("course_assignments.id"), unique=True, nullable=False)
    issued_at = Column(DateTime, default=datetime.utcnow)
    score = Column(Float, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    employee = relationship("Employee", back_populates="certificates")
    assignment = relationship("CourseAssignment", back_populates="certificate")
