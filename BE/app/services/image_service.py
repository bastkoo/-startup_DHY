import os

import cloudinary
import cloudinary.uploader
from cloudinary.exceptions import Error as CloudinaryError
from flask import abort, request


def cloudinary_error_message(error):
    """Translate known errors without exposing upstream credentials/signatures."""
    message = str(error).lower()
    if "cloud_name" in message or "cloud name" in message:
        return ("Cloudinary từ chối Cloud name. Kiểm tra CLOUDINARY_CLOUD_NAME trong BE/.env "
                "theo Cloud name trên Dashboard Cloudinary, rồi khởi động lại backend.")
    if "api_key" in message or "api key" in message:
        return ("Cloudinary từ chối API key. Kiểm tra CLOUDINARY_API_KEY có thuộc đúng "
                "Cloud name đang dùng, rồi khởi động lại backend.")
    if "signature" in message or "api_secret" in message or "api secret" in message:
        return ("Cloudinary không xác thực được chữ ký. Kiểm tra CLOUDINARY_API_SECRET và API key "
                "thuộc cùng Cloud name, đồng thời kiểm tra giờ hệ thống, rồi khởi động lại backend.")
    if "invalid image" in message or "image file" in message or "unsupported" in message:
        return "Cloudinary không nhận dạng được ảnh. Hãy chọn file JPG, PNG hoặc WebP hợp lệ."
    if "timeout" in message or "timed out" in message:
        return "Kết nối tới Cloudinary quá thời gian chờ. Vui lòng thử tải ảnh lại."
    return "Không tải được ảnh lên Cloudinary. Kiểm tra cấu hình và thử lại."


def cloudinary_credentials():
    options = {"cloud_name": os.getenv("CLOUDINARY_CLOUD_NAME"),
               "api_key": os.getenv("CLOUDINARY_API_KEY"),
               "api_secret": os.getenv("CLOUDINARY_API_SECRET")}
    config = cloudinary.config()
    if not all(options.values()) and not all(getattr(config, key, None) for key in options):
        abort(503, description="Cloudinary chưa được cấu hình. Kiểm tra các biến CLOUDINARY trong backend.")
    return options if all(options.values()) else {}


def upload_bracelet_image():
    file = request.files.get("file")
    if file is None or not file.filename:
        abort(400, description="Vui lòng chọn một hình ảnh.")
    if file.mimetype not in ("image/jpeg", "image/png", "image/webp"):
        abort(400, description="Chỉ hỗ trợ ảnh JPG, PNG hoặc WebP.")
    content = file.read(10 * 1024 * 1024 + 1)
    if not content or len(content) > 10 * 1024 * 1024:
        abort(400, description="Mỗi ảnh phải có dung lượng từ 1 byte đến 10 MB.")
    credentials = cloudinary_credentials()
    try:
        result = cloudinary.uploader.upload(
            content, resource_type="image", folder="khoinghiep/bracelets", secure=True,
            allowed_formats=["jpg", "jpeg", "png", "webp"],
            unique_filename=True, overwrite=False, timeout=60, **credentials,
        )
    except CloudinaryError as error:
        abort(502, description=cloudinary_error_message(error))
    url = result.get("secure_url", "")
    if not url.startswith("https://") or len(url) > 255:
        abort(502, description="Cloudinary trả về đường dẫn ảnh không phù hợp. Vui lòng thử lại.")
    return {"url": url}
