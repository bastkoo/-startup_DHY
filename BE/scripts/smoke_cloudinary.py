"""Optional real upload check. Deletes only the test asset it creates."""
import os
import sys
from pathlib import Path
from unittest.mock import patch

import cloudinary.uploader
from cloudinary.exceptions import Error as CloudinaryError

from scripts.preview_admin import app


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    original_upload = cloudinary.uploader.upload
    uploaded = []

    def capture(*args, **kwargs):
        try:
            result = original_upload(*args, **kwargs)
        except CloudinaryError as error:
            # Match known reasons locally; never print error text containing keys/signatures.
            message = str(error).lower()
            reasons = {"signature": "Invalid signature / secret", "api key": "API key rejected",
                       "api_key": "API key rejected", "cloud name": "Cloud name rejected",
                       "cloud_name": "Cloud name rejected", "timeout": "Network timeout",
                       "image file": "Invalid image file", "invalid image": "Invalid image content",
                       "file parameter": "Invalid upload file parameter"}
            print("Cloudinary diagnostic:", next((label for key, label in reasons.items() if key in message), type(error).__name__))
            raise
        uploaded.append(result)
        return result

    client = app.test_client()
    login = client.post("/api/v1/auth/login", json={"phone": "0900000001"})
    headers = {"Authorization": f"Bearer {login.json['token']}"}
    try:
        logo = Path(__file__).parents[2] / "FE/src/assets/logo.png"
        with logo.open("rb") as file, patch("cloudinary.uploader.upload", capture):
            response = client.post("/api/v1/admin/images", headers=headers, data={"file": (file, "upload-check.png")})
        if response.status_code != 201:
            print("Cloudinary check failed:", response.status_code, response.json.get("message", "Unknown error"))
            return 1
        print("Cloudinary API check: upload successful.")
    finally:
        for result in uploaded:
            options = {"cloud_name": os.getenv("CLOUDINARY_CLOUD_NAME"),
                       "api_key": os.getenv("CLOUDINARY_API_KEY"),
                       "api_secret": os.getenv("CLOUDINARY_API_SECRET")}
            credentials = options if all(options.values()) else {}
            cleaned = cloudinary.uploader.destroy(result["public_id"], resource_type="image", **credentials)
            print("Test asset cleanup:", cleaned.get("result", "unknown"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
