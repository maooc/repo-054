from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.models import User, UserRole, Question, Course
from app.schemas.schemas import QuestionCreate, QuestionResponse, QuestionExamResponse
from app.utils.auth_deps import require_role

router = APIRouter(prefix="/questions", tags=["题目管理"])


@router.post("/", response_model=QuestionResponse, status_code=status.HTTP_201_CREATED)
def create_question(
    question_data: QuestionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role([UserRole.TRAINING_ADMIN]))
):
    course = db.query(Course).filter(Course.id == question_data.course_id).first()
    if not course:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="课程不存在"
        )
    
    question = Question(
        course_id=question_data.course_id,
        content=question_data.content,
        question_type=question_data.question_type,
        options=question_data.options,
        correct_answer=question_data.correct_answer,
        score=question_data.score
    )
    db.add(question)
    db.commit()
    db.refresh(question)
    return question


@router.get("/", response_model=List[QuestionResponse])
def get_questions(
    course_id: int = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role([UserRole.TRAINING_ADMIN, UserRole.AUDITOR]))
):
    query = db.query(Question)
    if course_id:
        query = query.filter(Question.course_id == course_id)
    questions = query.all()
    return questions


@router.get("/exam/{course_id}", response_model=List[QuestionExamResponse])
def get_exam_questions(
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
    
    questions = db.query(Question).filter(Question.course_id == course_id).all()
    return questions
