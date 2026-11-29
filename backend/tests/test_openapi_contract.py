import os

# Contract test chi kiem tra OpenAPI schema (khong ket noi DB thật),
# nen cung cap gia tri mac dinh non-secret neu moi truong chua co backend/.env.
for _key, _default in {
    "DB_HOST": "localhost",
    "DB_PORT": "5432",
    "DB_NAME": "coursehub",
    "DB_USER": "ci_user",
    "DB_PASSWORD": "ci_password",
}.items():
    os.environ.setdefault(_key, _default)

from backend.app.main import app  # noqa: E402

REQUIRED_PATHS = {
    "/health",
    "/courses",
    "/sections",
    "/students/{student_id}/enrollments",
    "/enrollments",
    "/enrollments/{student_id}/{class_section_id}",
}


def test_required_paths_are_registered():
    paths = set(app.openapi()["paths"])
    missing = REQUIRED_PATHS - paths
    assert not missing, f"Missing API paths: {sorted(missing)}"


def test_enrollment_methods_are_registered():
    paths = app.openapi()["paths"]
    assert "get" in paths["/sections"]
    assert "post" in paths["/enrollments"]
    assert "delete" in paths["/enrollments/{student_id}/{class_section_id}"]
