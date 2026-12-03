import json
from threading import Lock
from time import monotonic
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from flask import abort

BASE_URL = "https://provinces.open-api.vn/api/v2"
_cache, _lock = {}, Lock()


def fetch_location(path):
    with _lock:
        cached = _cache.get(path)
        if cached and monotonic() - cached[0] < 3600:
            return cached[1]
    try:
        req = Request(BASE_URL + path, headers={"User-Agent": "KhoiNghiep-Address/1.0", "Accept": "application/json"})
        with urlopen(req, timeout=8) as response:
            data = json.loads(response.read(2 * 1024 * 1024))
    except HTTPError as error:
        if error.code == 404:
            abort(400, description="Mã tỉnh/phường không tồn tại.")
        abort(503, description="Dịch vụ địa chỉ chưa phản hồi. Vui lòng thử lại.")
    except (URLError, TimeoutError, ValueError, OSError):
        abort(503, description="Chưa tải được địa chỉ Việt Nam. Vui lòng kiểm tra kết nối và thử lại.")
    with _lock:
        _cache[path] = (monotonic(), data)
    return data


def provinces():
    data = fetch_location("/p/")
    if not isinstance(data, list):
        abort(503, description="Dữ liệu tỉnh thành không hợp lệ. Vui lòng thử lại.")
    return [{"code": row["code"], "name": row["name"]} for row in data]


def wards(province_code):
    data = fetch_location(f"/p/{province_code}?depth=2")
    if not isinstance(data, dict) or not isinstance(data.get("wards"), list):
        abort(503, description="Dữ liệu phường/xã không hợp lệ. Vui lòng thử lại.")
    return [{"code": row["code"], "name": row["name"]} for row in data["wards"]]


def resolve_address(province_code, ward_code):
    province = next((row for row in provinces() if row["code"] == province_code), None)
    ward = next((row for row in wards(province_code) if row["code"] == ward_code), None) if province else None
    if not province or not ward:
        abort(400, description="Phường/xã không thuộc tỉnh/thành phố đã chọn.")
    return province["name"], ward["name"]
