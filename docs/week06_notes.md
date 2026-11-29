# Buổi 6 - Docker, Testing, CI

## Môi trường
- OS: Windows (PowerShell)
- Docker version: Docker `29.2.1` / Docker Compose `v5.0.2` (Docker Desktop)
- Python / Node version: Python `3.13.14` (`.venv`), Node `v24.21.0` / npm `11.19.0`
- Base images & CI đồng bộ theo máy: `python:3.13-slim`, `node:24-alpine`, `nginx:alpine`
- PostgreSQL: `postgresql-x64-16` chạy trên máy host (`host.docker.internal:5432`, giữ nguyên dữ liệu từ Buổi 1–5)

## Kết quả local
- `python -m compileall -q backend`: Pass (exit code `0`)
- `pytest backend/tests -v`: `2 passed in 0.72s` (`test_required_paths_are_registered`, `test_enrollment_methods_are_registered` kèm kiểm tra `GET /sections`, `POST /enrollments`, `DELETE /enrollments/{student_id}/{class_section_id}`)
- `npm.cmd test` (trong `frontend/`): `9/9 passed` (`tests/api.test.mjs`)
- `npm.cmd run build` (trong `frontend/`): Pass (`vite build`, tạo `dist/` thành công)
- `docker build -f backend/Dockerfile -t coursehub-backend:week06 .`: Pass (build context `22.33kB`, không chứa `.env` / `.venv`)
- `docker build -f frontend/Dockerfile --build-arg VITE_API_BASE_URL=/api -t coursehub-frontend:week06 .`: Pass (build context `58.90kB`, multi-stage Node → Nginx)
- `docker compose config --quiet`: Pass (exit code `0`)
- `docker compose up -d --build --wait`: Pass (`coursehub-backend-1` trạng thái `healthy`, `coursehub-frontend-1` cổng `8080:80`)

## Một luồng tích hợp đã kiểm tra (3 tầng: Nginx → FastAPI → PostgreSQL)
- **Kiểm tra nền**:
  - `GET http://127.0.0.1:8000/health` → `200` (`{"status": "ok", "database": "connected"}`)
  - `GET http://127.0.0.1:8080/` → `200` (Nginx phục vụ React `index.html`)
  - `GET http://127.0.0.1:8080/api/courses` (`200`, 3 môn), `/api/sections` (`200`, 5 lớp), `/api/students/22000004/enrollments` (`200`), `/api/students/99999999/enrollments` (`404`)
- **Đăng ký lớp (`WEB-01`, trước khi đăng ký `enrolled=2, remaining=1`)**:
  - Request: `POST http://127.0.0.1:8080/api/enrollments` với `{"student_id": "22000004", "class_section_id": "WEB-01"}`
  - HTTP status: `201 Created` (Nginx log nhận `POST /api/enrollments`, Backend log nhận `POST /enrollments` từ container Nginx)
  - SQL xác nhận: `enrollments` có 1 bản ghi `(22000004, WEB-01)`; `v_section_summary` cập nhật `enrolled=3, remaining=0`; `enrollment_events` ghi nhận `event_type='CREATED', source='api', dataset='demo'`
- **Hủy đăng ký (`WEB-01`) để trả dữ liệu về trạng thái sạch**:
  - Request: `DELETE http://127.0.0.1:8080/api/enrollments/22000004/WEB-01`
  - HTTP status: `204 No Content`
  - SQL xác nhận: `enrollments` còn 0 bản ghi; `v_section_summary` trở về `enrolled=2, remaining=1`; `enrollment_events` ghi nhận `event_type='CANCELLED', source='api', dataset='demo'`

## Debug / AI
1. **Bảo vệ secret `.env.docker` trong Git và Docker build**:
   - Vấn đề: `.gitignore` từ Buổi 5 mới chặn `.env` và `.env.local`, chưa chặn `.env.docker` và `.pytest_cache/`.
   - Cách xử lý & xác minh: Bổ sung `.env.docker` và `.pytest_cache/` vào `.gitignore`, tạo `.dockerignore`, kiểm tra bằng `git check-ignore -v backend/.env backend/.env.docker frontend/.env.local` và quan sát kích thước build context (`22.33kB` / `58.90kB`).
2. **Import `backend.app.main` trên GitHub Actions CI không có `backend/.env`**:
   - Vấn đề: `backend/app/database.py` kiểm tra 5 biến `DB_*` ngay lúc import; trên CI không commit `.env` nên `pytest` sẽ gặp `RuntimeError` nếu thiếu biến.
   - Cách xử lý & xác minh: Giữ nguyên `backend/app/database.py` (không sửa code nghiệp vụ), bổ sung biến môi trường non-secret trong job `backend` của `.github/workflows/ci.yml` và `os.environ.setdefault` trong `backend/tests/test_openapi_contract.py` (vì contract test chỉ kiểm tra OpenAPI schema, không mở kết nối DB thật). Đã xác minh `pytest backend/tests -v` pass `2/2`.

## Pull Request / CI
- Branch: `week_6`
- PR: *(cập nhật link sau khi push và mở Pull Request trên GitHub)*
- Reviewer: *(cập nhật sau khi review)*
- CI run: `.github/workflows/ci.yml` gồm 3 job `backend`, `frontend` (chạy song song) và `docker` (`needs: [backend, frontend]`) — *(cập nhật kết quả pass/fail sau khi push)*
