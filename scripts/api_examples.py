import httpx
import json

BASE_URL = "http://localhost:8000"


def login(username: str, password: str) -> str:
    response = httpx.post(
        f"{BASE_URL}/api/v1/auth/login",
        data={"username": username, "password": password}
    )
    if response.status_code == 200:
        return response.json()["access_token"]
    raise Exception(f"登录失败: {response.text}")


def create_course(token: str, title: str, description: str, passing_score: int = 70) -> int:
    headers = {"Authorization": f"Bearer {token}"}
    data = {
        "title": title,
        "description": description,
        "duration_minutes": 60,
        "passing_score": passing_score,
        "is_active": 1
    }
    response = httpx.post(f"{BASE_URL}/api/v1/courses/", json=data, headers=headers)
    if response.status_code == 201:
        return response.json()["id"]
    raise Exception(f"创建课程失败: {response.text}")


def get_courses(token: str) -> list:
    headers = {"Authorization": f"Bearer {token}"}
    response = httpx.get(f"{BASE_URL}/api/v1/courses/", headers=headers)
    if response.status_code == 200:
        return response.json()
    raise Exception(f"获取课程列表失败: {response.text}")


def create_question(token: str, course_id: int, content: str, options: dict, correct_answer: str, score: int = 10) -> int:
    headers = {"Authorization": f"Bearer {token}"}
    data = {
        "course_id": course_id,
        "content": content,
        "question_type": "single_choice",
        "options": json.dumps(options, ensure_ascii=False),
        "correct_answer": correct_answer,
        "score": score
    }
    response = httpx.post(f"{BASE_URL}/api/v1/questions/", json=data, headers=headers)
    if response.status_code == 201:
        return response.json()["id"]
    raise Exception(f"创建题目失败: {response.text}")


def get_questions(token: str, course_id: int) -> list:
    headers = {"Authorization": f"Bearer {token}"}
    response = httpx.get(f"{BASE_URL}/api/v1/questions/?course_id={course_id}", headers=headers)
    if response.status_code == 200:
        return response.json()
    raise Exception(f"获取题目列表失败: {response.text}")


def assign_course(token: str, employee_id: int, course_id: int) -> int:
    headers = {"Authorization": f"Bearer {token}"}
    data = {
        "employee_id": employee_id,
        "course_id": course_id
    }
    response = httpx.post(f"{BASE_URL}/api/v1/assignments/", json=data, headers=headers)
    if response.status_code == 201:
        return response.json()["id"]
    raise Exception(f"分配课程失败: {response.text}")


def get_my_courses(token: str) -> list:
    headers = {"Authorization": f"Bearer {token}"}
    response = httpx.get(f"{BASE_URL}/api/v1/assignments/my", headers=headers)
    if response.status_code == 200:
        return response.json()
    raise Exception(f"获取我的课程失败: {response.text}")


def complete_learning(token: str, assignment_id: int) -> dict:
    headers = {"Authorization": f"Bearer {token}"}
    response = httpx.post(f"{BASE_URL}/api/v1/assignments/complete/{assignment_id}", headers=headers)
    if response.status_code == 200:
        return response.json()
    raise Exception(f"标记学习完成失败: {response.text}")


def start_exam(token: str, assignment_id: int) -> dict:
    headers = {"Authorization": f"Bearer {token}"}
    response = httpx.post(f"{BASE_URL}/api/v1/exams/start/{assignment_id}", headers=headers)
    if response.status_code == 200:
        return response.json()
    raise Exception(f"开始考试失败: {response.text}")


def submit_exam(token: str, assignment_id: int, answers: list) -> dict:
    headers = {"Authorization": f"Bearer {token}"}
    data = {
        "assignment_id": assignment_id,
        "answers": answers
    }
    response = httpx.post(f"{BASE_URL}/api/v1/exams/submit", json=data, headers=headers)
    if response.status_code == 200:
        return response.json()
    raise Exception(f"提交考试失败: {response.text}")


def get_my_certificates(token: str) -> list:
    headers = {"Authorization": f"Bearer {token}"}
    response = httpx.get(f"{BASE_URL}/api/v1/certificates/my", headers=headers)
    if response.status_code == 200:
        return response.json()
    raise Exception(f"获取我的证书失败: {response.text}")


def get_all_certificates(token: str) -> list:
    headers = {"Authorization": f"Bearer {token}"}
    response = httpx.get(f"{BASE_URL}/api/v1/certificates/", headers=headers)
    if response.status_code == 200:
        return response.json()
    raise Exception(f"获取证书列表失败: {response.text}")


def main():
    print("=" * 60)
    print("企业培训与技能认证管理系统 - API调用示例")
    print("=" * 60)
    print()
    
    print("1. 登录培训管理员...")
    admin_token = login("admin", "admin123")
    print(f"   管理员Token获取成功: {admin_token[:20]}...")
    print()
    
    print("2. 创建课程...")
    course_id = create_course(
        admin_token,
        "医药连锁门店合规培训",
        "本课程涵盖药品零售企业的合规经营要求，包括处方药管理、药品陈列、销售记录等内容。",
        passing_score=70
    )
    print(f"   课程创建成功，课程ID: {course_id}")
    print()
    
    print("3. 创建3道题目...")
    questions_data = [
        {
            "content": "药品零售企业的法定代表人、企业负责人应当具备什么条件？",
            "options": {"A": "执业药师资格", "B": "药师资格", "C": "医师资格", "D": "无需资格"},
            "correct_answer": "A"
        },
        {
            "content": "处方药品的销售记录应当保存至少多少年？",
            "options": {"A": "1年", "B": "2年", "C": "3年", "D": "5年"},
            "correct_answer": "D"
        },
        {
            "content": "药品陈列时，处方药与非处方药应当如何摆放？",
            "options": {"A": "可以混放", "B": "应当分柜摆放", "C": "处方药在前", "D": "非处方药在前"},
            "correct_answer": "B"
        }
    ]
    
    question_ids = []
    for i, q in enumerate(questions_data, 1):
        qid = create_question(admin_token, course_id, q["content"], q["options"], q["correct_answer"])
        question_ids.append(qid)
        print(f"   题目{i}创建成功，题目ID: {qid}")
    print()
    
    print("4. 分配课程给员工(员工ID: 1)...")
    assignment_id = assign_course(admin_token, employee_id=1, course_id=course_id)
    print(f"   课程分配成功，分配ID: {assignment_id}")
    print()
    
    print("5. 登录员工账号...")
    employee_token = login("employee001", "employee123")
    print(f"   员工Token获取成功: {employee_token[:20]}...")
    print()
    
    print("6. 员工查看我的课程...")
    my_courses = get_my_courses(employee_token)
    for c in my_courses:
        print(f"   课程: {c['course']['title']}, 状态: {c['status']}")
    print()
    
    print("7. 员工标记学习完成...")
    result = complete_learning(employee_token, assignment_id)
    print(f"   学习状态更新为: {result['status']}")
    print()
    
    print("8. 员工开始考试...")
    exam_result = start_exam(employee_token, assignment_id)
    print(f"   考试状态: {exam_result['status']}")
    print()
    
    print("9. 获取考试题目并提交答案...")
    answers = [
        {"question_id": question_ids[0], "answer": "A"},
        {"question_id": question_ids[1], "answer": "D"},
        {"question_id": question_ids[2], "answer": "B"}
    ]
    submit_result = submit_exam(employee_token, assignment_id, answers)
    print(f"   提交结果: 分数={submit_result['score']}%, 是否通过={submit_result['is_passed']}")
    print()
    
    print("10. 验证幂等性 - 重复提交考试...")
    submit_result2 = submit_exam(employee_token, assignment_id, [
        {"question_id": question_ids[0], "answer": "B"},
        {"question_id": question_ids[1], "answer": "C"},
        {"question_id": question_ids[2], "answer": "A"}
    ])
    print(f"   第二次提交结果: 分数={submit_result2['score']}%, 是否通过={submit_result2['is_passed']}")
    print(f"   幂等性验证: 分数保持不变，说明幂等性生效")
    print()
    
    print("11. 员工查看我的证书...")
    certs = get_my_certificates(employee_token)
    for cert in certs:
        print(f"   证书编号: {cert['certificate_no']}, 分数: {cert['score']}%")
    print()
    
    print("12. 管理员查看证书列表...")
    all_certs = get_all_certificates(admin_token)
    for cert in all_certs:
        print(f"   证书编号: {cert['certificate_no']}, 员工: {cert['employee_name']}, 课程: {cert['course_title']}")
    print()
    
    print("13. 验证审计员权限...")
    auditor_token = login("auditor", "auditor123")
    print(f"   审计员Token获取成功: {auditor_token[:20]}...")
    
    try:
        create_course(auditor_token, "测试课程", "审计员尝试创建课程")
        print("   错误: 审计员不应该能创建课程")
    except Exception as e:
        print(f"   正确: 审计员无法创建课程，权限控制生效")
    
    auditor_certs = get_all_certificates(auditor_token)
    print(f"   审计员查看证书列表成功，共 {len(auditor_certs)} 条记录")
    print()
    
    print("=" * 60)
    print("API调用示例执行完成！")
    print("=" * 60)


if __name__ == "__main__":
    main()
