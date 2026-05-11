FROM postgres:15-bookworm

ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PGDATA=/var/lib/postgresql/data
ENV DATABASE_URL=postgresql://postgres:postgres@127.0.0.1:5432/training_system
ENV SECRET_KEY=your-secret-key-change-in-production
ENV LC_ALL=en_US.UTF-8
ENV LANG=en_US.UTF-8
ENV LANGUAGE=en_US.UTF-8

RUN apt-get update && apt-get install -y --no-install-recommends \
    locales \
    python3 \
    python3-venv \
    python3-dev \
    python3-pip \
    gcc \
    libpq-dev \
    git \
    && sed -i '/en_US.UTF-8/s/^# //g' /etc/locale.gen \
    && locale-gen en_US.UTF-8 \
    && update-locale LANG=en_US.UTF-8 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN python3 -m pip install --no-cache-dir --break-system-packages -r requirements.txt

COPY . .

RUN chmod +x start.sh

RUN git init && \
    git config user.email "docker@localhost" && \
    git config user.name "Docker Build" && \
    git add -A && \
    git commit -m "baseline"

EXPOSE 8000

CMD ["./start.sh"]
