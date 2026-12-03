"""Read-only HTTP smoke check. Never prints login payloads, tokens or personal data."""
import argparse
import json
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base-url', default='http://127.0.0.1:5000')
    parser.add_argument('--phone', help='Existing account; omitted means health checks only.')
    parser.add_argument('--timeout', type=int, default=25)
    args = parser.parse_args()
    base = args.base_url.rstrip('/')
    parsed = urlsplit(base)
    if parsed.scheme not in ('http', 'https') or parsed.username or parsed.password:
        parser.error('Use an HTTP(S) app URL without credentials.')
    failed = False

    def check(path, data=None, token=None):
        nonlocal failed
        headers = {'Content-Type': 'application/json'}
        if token:
            headers['Authorization'] = 'Bearer ' + token
        req = Request(base + '/api/v1' + path, data=json.dumps(data).encode() if data else None, headers=headers)
        start = time.monotonic()
        try:
            with urlopen(req, timeout=args.timeout) as response:
                payload = json.load(response)
                print(json.dumps({'path': path, 'http': response.status, 'seconds': round(time.monotonic() - start, 2)}), flush=True)
                return payload
        except HTTPError as error:
            failed = True
            payload = json.load(error)
            print(json.dumps({'path': path, 'http': error.code, 'code': payload.get('code'), 'seconds': round(time.monotonic() - start, 2)}), flush=True)
        except (URLError, TimeoutError, ValueError):
            failed = True
            print(json.dumps({'path': path, 'error': 'request_failed', 'seconds': round(time.monotonic() - start, 2)}), flush=True)

    check('/health')
    check('/health/ready')
    check('/payments/sepay/status')
    if args.phone:
        login = check('/auth/login', {'phone': args.phone})
        if login and login.get('token'):
            token = login['token']
            check('/auth/me', token=token)
            check('/account/usages', token=token)
            check('/account/cart', token=token)
            if login.get('user', {}).get('role') == 1:
                for path in ('/admin/orders', '/admin/renewals', '/admin/dashboard', '/admin/payments/sepay'):
                    check(path, token=token)
                for section in ('blood-groups', 'conditions', 'medications'):
                    listing = check('/admin/medical-reviews?section=' + section, token=token)
                    if listing and listing.get('items'):
                        check('/admin/medical-reviews/' + section + '/' + str(listing['items'][0]['id']), token=token)
                usages = check('/admin/usages', token=token)
                check('/admin/usages?status=admin_locked', token=token)
                if usages and usages.get('items'):
                    check('/admin/usages/' + str(usages['items'][0]['id']), token=token)
        else:
            failed = True
            print(json.dumps({'authentication': 'not_verified'}), flush=True)
    return int(failed)


if __name__ == '__main__':
    raise SystemExit(main())
