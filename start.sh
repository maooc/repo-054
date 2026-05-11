#!/bin/bash
set -e

cd /app

echo "初始化 PostgreSQL 数据目录..."
mkdir -p /var/run/postgresql
chown postgres:postgres /var/run/postgresql

if [ ! -d "$PGDATA" ] || [ ! -f "$PGDATA/PG_VERSION" ]; then
    mkdir -p "$PGDATA"
    chown postgres:postgres "$PGDATA"
    export LC_ALL="en_US.UTF-8"
    su - postgres -c "/usr/lib/postgresql/15/bin/initdb -D $PGDATA --encoding=UTF8 --locale=en_US.UTF-8"
fi

echo "配置 PostgreSQL 认证..."
echo "host all all 127.0.0.1/32 md5" >> "$PGDATA/pg_hba.conf"
echo "local all all trust" >> "$PGDATA/pg_hba.conf"

echo "启动 PostgreSQL..."
su - postgres -c "/usr/lib/postgresql/15/bin/pg_ctl -D $PGDATA -l /var/log/postgresql/postgresql.log start"

echo "等待 PostgreSQL 就绪..."
for i in $(seq 1 30); do
    if su - postgres -c "pg_isready -q" 2>/dev/null; then
        echo "PostgreSQL 已就绪！"
        break
    fi
    echo "等待 PostgreSQL 启动中... ($i/30)"
    sleep 1
done

echo "创建数据库 training_system..."
su - postgres -c "psql -c \"SELECT 1\" -d training_system" 2>/dev/null || su - postgres -c "createdb training_system"

echo "设置 postgres 用户密码..."
su - postgres -c "psql -c \"ALTER USER postgres WITH PASSWORD 'postgres';\""

echo "执行数据库迁移..."
cd /app && alembic -c alembic.ini upgrade head
echo "数据库迁移完成！"

echo "执行 seed 数据初始化..."
cd /app && python3 scripts/seed.py
echo "种子数据初始化完成！"

echo "启动应用服务器..."
cd /app && exec uvicorn app.main:app --host 0.0.0.0 --port 8000
