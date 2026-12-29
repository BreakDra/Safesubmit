# Lab 9, Bước 2: image chạy người dùng không đặc quyền, cài phụ thuộc có băm, dữ liệu ở /data.
# Build:  docker build -t safesubmit:1.0.0 .
# Chạy (chỉ cho máy chủ cục bộ truy cập):
#   docker run --rm -p 127.0.0.1:8000:8000 -e SS_SECRET_KEY=<chuỗi ≥32 ký tự> -v ssdata:/data safesubmit:1.0.0
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

RUN groupadd --system --gid 10001 ss \
 && useradd --system --uid 10001 --gid ss --no-create-home --shell /usr/sbin/nologin ss

WORKDIR /srv/safesubmit
COPY requirements.txt ./
RUN pip install --require-hashes -r requirements.txt

COPY app ./app
COPY ssctl.py ./

RUN mkdir -p /data/uploads \
 && chown -R ss:ss /data \
 && chmod 0700 /data

ENV SS_DB=/data/safesubmit.db \
    SS_UPLOAD_DIR=/data/uploads \
    SS_DATA_DIR=/data \
    SS_HOST=0.0.0.0 \
    SS_PORT=8000

USER ss
VOLUME ["/data"]
EXPOSE 8000
CMD ["python", "-m", "app"]
