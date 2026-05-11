# 企业培训与技能认证管理系统

企业培训与技能认证管理系统的 MVP 后端实现，技术栈使用 Python 3.12 + FastAPI + SQLAlchemy + Alembic + PostgreSQL。

**⚠️ 重要提示：本项目完全自动化，无需手动执行任何 Alembic 命令（revision / upgrade）或 seed 脚本。只需 Docker 构建并运行即可完成全部初始化。**

## 功能特性

- **培训管理员角色**: 创建课程和题目、分配课程给员工、查看证书列表
- **员工角色**: 学习课程、参加考试、查看证书
- **审计员角色**: 只读查看证书和考试结果
- **考试提交幂等**: 重复提交考试返回已有结果，避免重复生成证书
- **学习/考试状态机**: assigned → learning → completed → passed/failed

## 技术栈

- **Python**: 3.12
- **Web框架**: FastAPI 0.109.0
- **ORM**: SQLAlchemy 2.0.25
- **数据库迁移**: Alembic 1.13.1
- **数据库**: PostgreSQL 15
- **认证**: JWT (python-jose)
- **密码哈希**: passlib[bcrypt]

## 数据表设计 (7张表)

| 表名 | 说明 |
|------|------|
| users | 用户账号表 |
| employees | 员工信息表 |
| courses | 课程表 |
| course_assignments | 课程分配表 |
| questions | 题目表 |
| exam_attempts | 考试记录表 |
| certificates | 证书表 |

## API 接口 (13个)

| 接口 | 方法 | 说明 | 权限 |
|------|------|------|------|
| /api/v1/auth/login | POST | 登录 | 公开 |
| /api/v1/auth/me | GET | 获取当前用户信息 | 已登录 |
| /api/v1/courses/ | POST | 创建课程 | 培训管理员 |
| /api/v1/courses/ | GET | 课程列表 | 所有角色 |
| /api/v1/questions/ | POST | 创建题目 | 培训管理员 |
| /api/v1/questions/ | GET | 题目列表 | 培训管理员、审计员 |
| /api/v1/assignments/ | POST | 分配课程 | 培训管理员 |
| /api/v1/assignments/my | GET | 我的课程 | 员工 |
| /api/v1/assignments/complete/{id} | POST | 标记学习完成 | 员工 |
| /api/v1/exams/start/{id} | POST | 开始考试 | 员工 |
| /api/v1/exams/submit | POST | 提交考试 | 员工 |
| /api/v1/certificates/my | GET | 我的证书 | 员工 |
| /api/v1/certificates/ | GET | 证书列表 | 培训管理员、审计员 |

## 快速开始

### 1. 构建 Docker 镜像

```bash
docker build -t enterprise-management-system .
```

### 2. 运行容器

```bash
docker run -d -p 18054:8000 --name ems enterprise-management-system
```

启动过程会自动执行：
1. 初始化并启动 PostgreSQL 数据库
2. 创建 training_system 数据库
3. 执行 Alembic 数据库迁移（创建7张表和枚举类型）
4. 执行 seed 脚本初始化测试账号
5. 启动 FastAPI 应用服务器

### 3. 查看启动日志确认初始化完成

```bash
docker logs -f ems
```

看到以下输出表示初始化完成：
```
PostgreSQL 已就绪！
数据库迁移完成！
种子数据初始化完成！
```

### 4. 访问应用

- API 文档: http://localhost:18054/docs
- 健康检查: http://localhost:18054/health

## 测试账号

| 角色 | 用户名 | 密码 |
|------|--------|------|
| 培训管理员 | admin | admin123 |
| 审计员 | auditor | auditor123 |
| 员工1 | employee001 | employee123 |
| 员工2 | employee002 | employee123 |
| 员工3 | employee003 | employee123 |

## 验收步骤

### 步骤1: 管理员创建课程与题目

```bash
ADMIN_TOKEN=$(curl -s -X POST "http://localhost:18054/api/v1/auth/login" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=admin&password=admin123" | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

curl -X POST "http://localhost:18054/api/v1/courses/" \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "医药连锁门店合规培训",
    "description": "本课程涵盖药品零售企业的合规经营要求",
    "duration_minutes": 60,
    "passing_score": 70,
    "is_active": 1
  }'

curl -X POST "http://localhost:18054/api/v1/questions/" \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "course_id": 1,
    "content": "药品零售企业的法定代表人、企业负责人应当具备什么条件？",
    "question_type": "single_choice",
    "options": "{\"A\": \"执业药师资格\", \"B\": \"药师资格\", \"C\": \"医师资格\", \"D\": \"无需资格\"}",
    "correct_answer": "A",
    "score": 10
  }'
```

### 步骤2: 分配课程给员工

```bash
curl -X POST "http://localhost:18054/api/v1/assignments/" \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"employee_id": 1, "course_id": 1}'
```

### 步骤3: 员工完成学习并提交考试

```bash
EMPLOYEE_TOKEN=$(curl -s -X POST "http://localhost:18054/api/v1/auth/login" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=employee001&password=employee123" | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

curl -X POST "http://localhost:18054/api/v1/assignments/complete/1" \
  -H "Authorization: Bearer $EMPLOYEE_TOKEN"

curl -X POST "http://localhost:18054/api/v1/exams/start/1" \
  -H "Authorization: Bearer $EMPLOYEE_TOKEN"

curl -X POST "http://localhost:18054/api/v1/exams/submit" \
  -H "Authorization: Bearer $EMPLOYEE_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "assignment_id": 1,
    "answers": [
      {"question_id": 1, "answer": "A"},
      {"question_id": 2, "answer": "D"},
      {"question_id": 3, "answer": "B"}
    ]
  }'
```

### 步骤4: 查看证书

```bash
curl -X GET "http://localhost:18054/api/v1/certificates/my" \
  -H "Authorization: Bearer $EMPLOYEE_TOKEN"

curl -X GET "http://localhost:18054/api/v1/certificates/" \
  -H "Authorization: Bearer $ADMIN_TOKEN"
```

## 运行自动化测试

```bash
docker exec ems pytest tests/ -v
```

## 运行API示例脚本

```bash
docker exec ems python3 scripts/api_examples.py
```

## 停止服务

```bash
docker stop ems
docker rm ems
```
