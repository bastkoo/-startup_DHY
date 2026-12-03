import re
import time
import uuid

import cloudinary.uploader
import cloudinary.utils
from cloudinary.exceptions import Error as CloudinaryError
from flask import abort, request

from app.services.image_service import cloudinary_credentials, cloudinary_error_message


def validate_image_reference(reference, user_id, usage_id):
    pattern = rf"cloudinary-auth:khoinghiep/profiles/{user_id}/{usage_id}/[a-f0-9]{{32}}\.(jpg|jpeg|png|webp)"
    if reference and re.fullmatch(pattern, reference) is None:
        abort(400, description="Ảnh minh chứng không thuộc hồ sơ vòng này. Vui lòng tải lại ảnh.")


def image_preview(reference, user_id, usage_id):
    if not reference or not reference.startswith("cloudinary-auth:"):
        return None  # Never expose legacy public medical images.
    validate_image_reference(reference, user_id, usage_id)
    public_id, file_format = reference.removeprefix("cloudinary-auth:").rsplit(".", 1)
    return cloudinary.utils.private_download_url(public_id, file_format, resource_type="image", type="authenticated",
                                                expires_at=int(time.time()) + 300, attachment=False,
                                                **cloudinary_credentials())


def upload_profile_image(user_id, usage_id):
    file = request.files.get("file")
    if file is None or file.mimetype not in ("image/jpeg", "image/png", "image/webp"):
        abort(400, description="Chọn ảnh JPG, PNG hoặc WebP.")
    content = file.read(10 * 1024 * 1024 + 1)
    if not content or len(content) > 10 * 1024 * 1024:
        abort(400, description="Ảnh phải có dung lượng từ 1 byte đến 10 MB.")
    public_id = f"khoinghiep/profiles/{user_id}/{usage_id}/{uuid.uuid4().hex}"
    try:
        result = cloudinary.uploader.upload(content, public_id=public_id, type="authenticated", resource_type="image",
                                            allowed_formats=["jpg", "jpeg", "png", "webp"], overwrite=False,
                                            timeout=60, **cloudinary_credentials())
    except CloudinaryError as error:
        abort(502, description=cloudinary_error_message(error))
    file_format = result.get("format", "")
    if result.get("public_id") != public_id or file_format not in ("jpg", "jpeg", "png", "webp"):
        abort(502, description="Cloudinary trả về thông tin ảnh không hợp lệ.")
    reference = f"cloudinary-auth:{public_id}.{file_format}"
    return {"reference": reference, "url": image_preview(reference, user_id, usage_id)}
