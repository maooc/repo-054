from typing import List, Dict
from datetime import datetime
import json
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.models import (
    User, UserRole, Employee, Course, CourseAssignment, CourseAssignmentStatus,
    Question, ExamAttempt, ExamAttemptStatus, Certificate
)
from app.schemas.schemas import (
    ExamSubmitRequest, ExamAttemptResponse, MessageResponse, QuestionExamResponse
)
from app.utils.auth_deps import get_current_user, require_role

router = APIRouter(prefix="/exams", tags=["考试管理"])


@router.post("/start/{assignment_id}", response_model=ExamAttemptResponse)
def start_exam(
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
    
    existing_attempt = db.query(ExamAttempt).filter(
        ExamAttempt.assignment_id == assignment_id
    ).first()
    
    if existing_attempt:
        if existing_attempt.status == ExamAttemptStatus.SUBMITTED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="该考试已提交，无法再次开始"
            )
        return existing_attempt
    
    if assignment.status not in [CourseAssignmentStatus.COMPLETED]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="请先完成学习"
        )
    
    exam_attempt = ExamAttempt(
        assignment_id=assignment_id,
        status=ExamAttemptStatus.IN_PROGRESS,
        started_at=datetime.utcnow()
    )
    db.add(exam_attempt)
    db.commit()
    db.refresh(exam_attempt)
    
    return exam_attempt


@router.post("/submit", response_model=ExamAttemptResponse)
def submit_exam(
    submit_data: ExamSubmitRequest,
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
        CourseAssignment.id == submit_data.assignment_id,
        CourseAssignment.employee_id == employee.id
    ).first()
    
    if not assignment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="课程分配不存在"
        )
    
    existing_attempt = db.query(ExamAttempt).filter(
        ExamAttempt.assignment_id == submit_data.assignment_id
    ).first()
    
    if existing_attempt and existing_attempt.status == ExamAttemptStatus.SUBMITTED:
        return existing_attempt
    
    if not existing_attempt:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="请先开始考试"
        )
    
    course = db.query(Course).filter(Course.id == assignment.course_id).first()
    questions = db.query(Question).filter(Question.course_id == course.id).all()
    
    answer_dict = {a.question_id: a.answer for a in submit_data.answers}
    
    total_score = sum(q.score for q in questions)
    earned_score = 0
    
    for question in questions:
        user_answer = answer_dict.get(question.id, "")
        if user_answer == question.correct_answer:
            earned_score += question.score
    
    percentage = (earned_score / total_score * 100) if total_score > 0 else 0
    is_passed = percentage >= course.passing_score
    
    existing_attempt.status = ExamAttemptStatus.SUBMITTED
    existing_attempt.submitted_at = datetime.utcnow()
    existing_attempt.answers = json.dumps(answer_dict, ensure_ascii=False)
    existing_attempt.score = percentage
    existing_attempt.total_score = total_score
    existing_attempt.is_passed = 1 if is_passed else 0
    
    if is_passed:
        assignment.status = CourseAssignmentStatus.PASSED
        existing_certificate = db.query(Certificate).filter(
            Certificate.assignment_id == assignment.id
        ).first()
        
        if not existing_certificate:
            certificate_no = f"CERT-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}-{assignment.id}"
            certificate = Certificate(
                certificate_no=certificate_no,
                employee_id=assignment.employee_id,
                course_id=assignment.course_id,
                assignment_id=assignment.id,
                score=percentage
            )
            db.add(certificate)
    else:
        assignment.status = CourseAssignmentStatus.FAILED
    
    db.commit()
    db.refresh(existing_attempt)
    
    return existing_attempt


@router.get("/attempt/{assignment_id}", response_model=ExamAttemptResponse)
def get_exam_attempt(
    assignment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role([UserRole.TRAINING_ADMIN, UserRole.EMPLOYEE, UserRole.AUDITOR]))
):
    if current_user.role == UserRole.EMPLOYEE:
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
    
    attempt = db.query(ExamAttempt).filter(
        ExamAttempt.assignment_id == assignment_id
    ).first()
    
    if not attempt:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="考试记录不存在"
        )
    
    return attempt


@router.get("/questions/{course_id}", response_model=List[QuestionExamResponse])
def get_exam_questions_for_employee(
    course_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role([UserRole.EMPLOYEE]))
):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="课程不存在"
        )
    
    questions = db.query(Question).filter(Question.course_id == course_id).all()
    return questions
