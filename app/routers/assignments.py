from typing import List
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.database import get_db
from app.models.models import (
    User, UserRole, Employee, Course, CourseAssignment, CourseAssignmentStatus
)
from app.schemas.schemas import CourseAssignmentCreate, CourseAssignmentResponse, MessageResponse
from app.utils.auth_deps import get_current_user, require_role
from app.utils.response_mappers import (
    map_assignments_to_response,
    get_assignments_with_course
)

router = APIRouter(prefix="/assignments", tags=["课程分配"])


@router.post("/", response_model=CourseAssignmentResponse, status_code=status.HTTP_201_CREATED)
def assign_course(
    assignment_data: CourseAssignmentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role([UserRole.TRAINING_ADMIN]))
):
    employee = db.query(Employee).filter(Employee.id == assignment_data.employee_id).first()
    if not employee:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="员工不存在"
        )
    
    course = db.query(Course).filter(Course.id == assignment_data.course_id).first()
    if not course:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="课程不存在"
        )
    
    existing = db.query(CourseAssignment).filter(
        CourseAssignment.employee_id == assignment_data.employee_id,
        CourseAssignment.course_id == assignment_data.course_id
    ).first()
    
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="该员工已分配此课程"
        )
    
    assignment = CourseAssignment(
        employee_id=assignment_data.employee_id,
        course_id=assignment_data.course_id,
        status=CourseAssignmentStatus.ASSIGNED
    )
    
    try:
        db.add(assignment)
        db.commit()
        db.refresh(assignment)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="分配失败，请重试"
        )
    
    return assignment


@router.get("/my", response_model=List[CourseAssignmentResponse])
def get_my_courses(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role([UserRole.EMPLOYEE]))
):
    employee = db.query(Employee).filter(Employee.user_id == current_user.id).first()
    if not employee:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="员工信息不存在"
        )
    
    assignments = get_assignments_with_course(db, employee_id=employee.id)
    return map_assignments_to_response(assignments)


@router.post("/start/{assignment_id}", response_model=CourseAssignmentResponse)
def start_learning(
    assignment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role([UserRole.EMPLOYEE]))
):
    employee = db.query(Employee).filter(Employee.user_id == current_user.id).first()
    if not employee:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="员工信息不存在"
        )
    
    assignment = db.query(CourseAssignment).filter(
        CourseAssignment.id == assignment_id,
        CourseAssignment.employee_id == employee.id
    ).first()
    
    if not assignment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="课程分配不存在"
        )
    
    if assignment.status == CourseAssignmentStatus.ASSIGNED:
        assignment.status = CourseAssignmentStatus.LEARNING
        assignment.started_at = datetime.utcnow()
        db.commit()
        db.refresh(assignment)
    
    return assignment


@router.post("/complete/{assignment_id}", response_model=CourseAssignmentResponse)
def mark_learning_complete(
    assignment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role([UserRole.EMPLOYEE]))
):
    employee = db.query(Employee).filter(Employee.user_id == current_user.id).first()
    if not employee:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="员工信息不存在"
        )
    
    assignment = db.query(CourseAssignment).filter(
        CourseAssignment.id == assignment_id,
        CourseAssignment.employee_id == employee.id
    ).first()
    
    if not assignment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="课程分配不存在"
        )
    
    allowed_states = [CourseAssignmentStatus.ASSIGNED, CourseAssignmentStatus.LEARNING]
    if assignment.status not in allowed_states:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"当前状态为 {assignment.status.value}，无法标记学习完成"
        )
    
    assignment.status = CourseAssignmentStatus.COMPLETED
    assignment.completed_at = datetime.utcnow()
    db.commit()
    db.refresh(assignment)
    
    return assignment


@router.get("/", response_model=List[CourseAssignmentResponse])
def get_all_assignments(
    employee_id: int = None,
    course_id: int = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role([UserRole.TRAINING_ADMIN, UserRole.AUDITOR]))
):
    assignments = get_assignments_with_course(db, employee_id=employee_id, course_id=course_id)
    return map_assignments_to_response(assignments)
