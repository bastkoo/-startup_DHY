"""SePay checkout signing and read-only server verification. Secrets stay here."""
import base64
import hashlib
import hmac
import ipaddress
import json
import os
from dataclasses import dataclass
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlsplit, urlunsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from flask import current_app

HOSTS = {
    'sandbox': ('https://pay-sandbox.sepay.vn/v1/checkout/init', 'https://pgapi-sandbox.sepay.vn'),
    'production': ('https://pay.sepay.vn/v1/checkout/init', 'https://pgapi.sepay.vn'),
}
SIGNED_FIELDS = ('order_amount', 'merchant', 'currency', 'operation', 'order_description',
                 'order_invoice_number', 'customer_id', 'payment_method', 'success_url', 'error_url', 'cancel_url')


class GatewayError(Exception):
    pass


@dataclass(frozen=True, repr=False)
class Settings:
    environment: str
    merchant: str
    secret: str
    ipn_secret: str
    checkout_url: str
    api_url: str


def load_config(app):
    keys = ['SEPAY_ENV', 'SEPAY_PRODUCTION_ENABLED', 'SEPAY_FRONTEND_URL', 'SEPAY_SUCCESS_URL', 'SEPAY_ERROR_URL', 'SEPAY_CANCEL_URL']
    for prefix in ('SEPAY_', 'SEPAY_PRODUCTION_'):
        keys.extend(prefix + suffix for suffix in ('MERCHANT_ID', 'SECRET_KEY', 'IPN_SECRET_KEY', 'CHECKOUT_URL', 'API_BASE_URL'))
    for key in keys:
        app.config[key] = '' if app.testing else os.getenv(key, '')
    app.config['SEPAY_ENV'] = 'sandbox' if app.testing else os.getenv('SEPAY_ENV', 'sandbox').lower()
    app.config['SEPAY_PRODUCTION_ENABLED'] = False if app.testing else os.getenv('SEPAY_PRODUCTION_ENABLED', 'false').lower() == 'true'


def settings(environment=None, checkout=False):
    environment = environment or current_app.config.get('SEPAY_ENV', 'sandbox')
    if environment not in HOSTS:
        raise GatewayError('Môi trường SePay không hợp lệ.')
    if checkout and environment == 'production' and current_app.config.get('SEPAY_PRODUCTION_ENABLED') is not True:
        raise GatewayError('Thanh toán thật chưa được bật trên máy chủ.')
    prefix = 'SEPAY_PRODUCTION_' if environment == 'production' else 'SEPAY_'
    values = [str(current_app.config.get(prefix + key) or '').strip() for key in ('MERCHANT_ID', 'SECRET_KEY', 'IPN_SECRET_KEY')]
    if not all(values) or values[1] == values[2]:
        raise GatewayError('Cấu hình SePay chưa đủ hoặc khóa merchant và IPN chưa được tách riêng.')
    checkout_url = str(current_app.config.get(prefix + 'CHECKOUT_URL') or HOSTS[environment][0]).rstrip('/')
    api_url = str(current_app.config.get(prefix + 'API_BASE_URL') or HOSTS[environment][1]).rstrip('/')
    if (checkout_url, api_url) != HOSTS[environment]:
        raise GatewayError('Địa chỉ SePay không khớp môi trường đã chọn.')
    if (environment == 'sandbox' and values[1].startswith('spsk_live_')) or (environment == 'production' and values[1].startswith('spsk_test_')):
        raise GatewayError('Khóa merchant SePay không khớp môi trường.')
    return Settings(environment, *values, checkout_url, api_url)


def capabilities():
    try:
        config = settings(checkout=True)
        return {'enabled': True, 'environment': config.environment, 'return_configured': bool(current_app.config.get('SEPAY_FRONTEND_URL') or current_app.config.get('SEPAY_SUCCESS_URL'))}
    except GatewayError as error:
        return {'enabled': False, 'environment': current_app.config.get('SEPAY_ENV', 'sandbox'), 'message': str(error)}


def signature(fields, secret):
    value = ','.join(f'{key}={fields[key]}' for key in SIGNED_FIELDS if fields.get(key) not in (None, '', 0, '0'))
    return base64.b64encode(hmac.new(secret.encode(), value.encode('utf-8'), hashlib.sha256).digest()).decode()


def return_url(kind, identifier, outcome):
    base = current_app.config.get('SEPAY_FRONTEND_URL') or ''
    explicit = current_app.config.get('SEPAY_' + outcome.upper() + '_URL') or ''
    if not base and not explicit:
        return None
    value = explicit.replace('{kind}', kind).replace('{id}', str(identifier)) if explicit else base
    parsed = urlsplit(value)
    if parsed.scheme != 'https' or not parsed.hostname or parsed.username or parsed.password or parsed.hostname in ('localhost', 'localhost.localdomain'):
        raise GatewayError('URL quay về SePay cần là địa chỉ HTTPS công khai của frontend.')
    try:
        if not ipaddress.ip_address(parsed.hostname).is_global:
            raise GatewayError('URL quay về SePay không được dùng IP nội bộ.')
    except ValueError:
        pass
    if explicit:
        return value
    route = 'order' if kind == 'order' else 'renewal'
    return urlunsplit((parsed.scheme, parsed.netloc, parsed.path or '/', '', f'/{route}/{identifier}?sepay={outcome}'))


def checkout_form(payment, kind, identifier):
    config = settings(payment.MoiTruong, checkout=True)
    if config.merchant != payment.MerchantId:
        raise GatewayError('Merchant hiện tại không khớp giao dịch đã khởi tạo.')
    fields = {'order_amount': str(payment.SoTien), 'merchant': config.merchant, 'currency': 'VND', 'operation': 'PURCHASE',
              'order_description': f'{"Don mua vong" if kind == "order" else "Gia han vong"} #{identifier}',
              'order_invoice_number': payment.MaThamChieu, 'payment_method': 'BANK_TRANSFER'}
    for outcome in ('success', 'error', 'cancel'):
        url = return_url(kind, identifier, outcome)
        if url:
            fields[outcome + '_url'] = url
    ordered = [{'name': key, 'value': fields[key]} for key in SIGNED_FIELDS if key in fields]
    ordered.extend([{'name': 'lang', 'value': 'vi'}, {'name': 'signature', 'value': signature(fields, config.secret)}])
    return {'action': config.checkout_url, 'method': 'POST', 'fields': ordered, 'environment': config.environment,
            'invoice_number': payment.MaThamChieu, 'amount': payment.SoTien}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def fetch_order(environment, invoice_number):
    config = settings(environment)
    credentials = base64.b64encode((config.merchant + ':' + config.secret).encode()).decode()
    request = Request(config.api_url + '/v1/order/detail/' + quote(invoice_number, safe=''),
                      headers={'Authorization': 'Basic ' + credentials, 'Accept': 'application/json'})
    try:
        with build_opener(NoRedirect()).open(request, timeout=10) as response:
            payload = json.loads(response.read(256 * 1024))
        if not isinstance(payload, dict):
            raise GatewayError('SePay trả dữ liệu tra cứu chưa hợp lệ.')
        data = payload.get('data')
        if not isinstance(data, dict):
            raise GatewayError('SePay trả dữ liệu tra cứu chưa hợp lệ.')
        return data
    except HTTPError as error:
        if error.code == 404:
            return None
        raise GatewayError('Chưa đối chiếu được giao dịch với SePay. Vui lòng thử lại sau.') from None
    except (URLError, TimeoutError, ValueError, OSError):
        raise GatewayError('Chưa kết nối được API SePay. Vui lòng thử lại sau.') from None


def authenticated_environments(provided):
    if not provided or len(provided) > 1024:
        return []
    matches = []
    for environment in HOSTS:
        try:
            config = settings(environment)
        except GatewayError:
            continue
        if hmac.compare_digest(provided.encode(), config.ipn_secret.encode()):
            matches.append(environment)
    return matches
