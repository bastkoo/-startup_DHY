from io import BytesIO

import pytest
from cloudinary.exceptions import Error as CloudinaryError

from app.services.image_service import cloudinary_error_message
from tests.test_admin import manager


@pytest.mark.parametrize("upstream, expected", [
    ("Invalid cloud_name private-value", "CLOUDINARY_CLOUD_NAME"),
    ("Unknown API key private-value", "CLOUDINARY_API_KEY"),
    ("Invalid Signature private-value", "CLOUDINARY_API_SECRET"),
    ("Invalid image file private-value", "JPG, PNG"),
    ("Request timed out private-value", "thời gian chờ"),
    ("Unknown issue private-value", "Kiểm tra cấu hình"),
])
def test_cloudinary_error_is_actionable_without_leaking_upstream(upstream, expected):
    result = cloudinary_error_message(CloudinaryError(upstream))
    assert expected in result
    assert "private-value" not in result


def test_upload_api_returns_safe_cloud_name_error(client, manager, monkeypatch):
    import cloudinary.uploader
    for key in ("CLOUDINARY_CLOUD_NAME", "CLOUDINARY_API_KEY", "CLOUDINARY_API_SECRET"):
        monkeypatch.setenv(key, "test-placeholder")

    def fail_upload(*args, **kwargs):
        raise CloudinaryError("Invalid cloud_name private-value")

    monkeypatch.setattr(cloudinary.uploader, "upload", fail_upload)
    response = client.post("/api/v1/admin/images", headers=manager,
                           data={"file": (BytesIO(b"mock-image"), "test.png")})
    assert response.status_code == 502
    assert "CLOUDINARY_CLOUD_NAME" in response.json["message"]
    assert "private-value" not in response.get_data(as_text=True)
