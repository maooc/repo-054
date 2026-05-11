import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy.orm import Session
from app.database import engine, SessionLocal
from app.models.models import User, Employee, UserRole
from app.utils.security import get_password_hash


def init_data(db: Session):
    print("开始初始化种子数据...")
    
    admin_user = db.query(User).filter(User.username == "admin").first()
    if not admin_user:
        admin_user = User(
            username="admin",
            password_hash=get_password_hash("admin123"),
            role=UserRole.TRAINING_ADMIN
        )
        db.add(admin_user)
        db.commit()
        db.refresh(admin_user)
        print(f"创建培训管理员: admin / admin123")
    else:
        print("培训管理员已存在: admin")
    
    auditor_user = db.query(User).filter(User.username == "auditor").first()
    if not auditor_user:
        auditor_user = User(
            username="auditor",
            password_hash=get_password_hash("auditor123"),
            role=UserRole.AUDITOR
        )
        db.add(auditor_user)
        db.commit()
        db.refresh(auditor_user)
        print(f"创建审计员: auditor / auditor123")
    else:
        print("审计员已存在: auditor")
    
    employee_users = [
        {
            "username": "employee001",
            "password": "employee123",
            "name": "张三",
            "employee_no": "EMP001",
            "store_name": "北京朝阳门店",
            "position": "店长"
        },
        {
            "username": "employee002",
            "password": "employee123",
            "name": "李四",
            "employee_no": "EMP002",
            "store_name": "上海浦东店",
            "position": "药师"
        },
        {
            "username": "employee003",
            "password": "employee123",
            "name": "王五",
            "employee_no": "EMP003",
            "store_name": "广州天河店",
            "position": "营业员"
        }
    ]
    
    for emp_data in employee_users:
        existing_user = db.query(User).filter(User.username == emp_data["username"]).first()
        if not existing_user:
            user = User(
                username=emp_data["username"],
                password_hash=get_password_hash(emp_data["password"]),
                role=UserRole.EMPLOYEE
            )
            db.add(user)
            db.flush()
            
            employee = Employee(
                user_id=user.id,
                name=emp_data["name"],
                employee_no=emp_data["employee_no"],
                store_name=emp_data["store_name"],
                position=emp_data["position"]
            )
            db.add(employee)
            print(f"创建员工: {emp_data['username']} / {emp_data['password']} ({emp_data['name']})")
        else:
            print(f"员工已存在: {emp_data['username']}")
    
    db.commit()
    print("\n种子数据初始化完成！")
    print("\n可用账号:")
    print("  - 培训管理员: admin / admin123")
    print("  - 审计员: auditor / auditor123")
    print("  - 员工1: employee001 / employee123 (张三)")
    print("  - 员工2: employee002 / employee123 (李四)")
    print("  - 员工3: employee003 / employee123 (王五)")


if __name__ == "__main__":
    db = SessionLocal()
    try:
        init_data(db)
    finally:
        db.close()
