from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.models import User, UserRole, Course
from app.schemas.schemas import CourseCreate, CourseResponse, MessageResponse
from app.utils.auth_deps import require_role

router = APIRouter(prefix="/courses", tags=["课程管理"])


@router.post("/", response_model=CourseResponse, status_code=status.HTTP_201_CREATED)
def create_course(
    course_data: CourseCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role([UserRole.TRAINING_ADMIN]))
):
    course = Course(
        title=course_data.title,
        description=course_data.description,
        duration_minutes=course_data.duration_minutes,
        passing_score=course_data.passing_score,
        is_active=course_data.is_active
    )
    db.add(course)
    db.commit()
    db.refresh(course)
    return course


@router.get("/", response_model=List[CourseResponse])
def get_courses(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role([UserRole.TRAINING_ADMIN, UserRole.EMPLOYEE, UserRole.AUDITOR]))
):
    courses = db.query(Course).filter(Course.is_active == 1).all()
    return courses


@router.get("/{course_id}", response_model=CourseResponse)
def get_course(
    course_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role([UserRole.TRAINING_ADMIN, UserRole.EMPLOYEE, UserRole.AUDITOR]))
):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="课程不存在"
        )
    return course
