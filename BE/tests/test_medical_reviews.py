from datetime import datetime, timezone

import pytest

from app.extensions import db
from app.models import NhomMau, TienSuBenhDiUng, ThuocDangDung
from tests.test_admin import manager
from tests.test_customer import customers, products
from tests.test_public_bracelets import bracelet, lookup

PREFIX = '/api/v1'
MODELS = {'blood-groups': (NhomMau, 'MaNhomMau'), 'conditions': (TienSuBenhDiUng, 'MaLoai'), 'medications': (ThuocDangDung, 'MaThuoc')}


@pytest.mark.parametrize('section', list(MODELS))
def test_approve_withdraw_edit_and_stale_approval(app, client, customers, bracelet, manager, section):
    model, key = MODELS[section]
    row = db.session.scalar(db.select(model).where(model.MaSuDung == bracelet.MaSuDung).order_by(getattr(model, key)))
    rid = getattr(row, key)
    path = f'{PREFIX}/admin/medical-reviews/{section}/{rid}'
    assert client.get(path).status_code == 401
    assert client.get(path, headers=customers[0][1]).status_code == 403
    assert client.put(path, headers=customers[0][1], json={'approved': True, 'version': 'x'}).status_code == 403
    snapshot = client.get(path, headers=manager)
    assert snapshot.status_code == 200 and snapshot.json['approved'] is False
    assert snapshot.headers['Cache-Control'] == 'no-store, private'
    assert 'public_token' not in snapshot.json and 'image_ref' not in snapshot.json
    approved = client.put(path, headers=manager, json={'approved': True, 'version': snapshot.json['version']})
    assert approved.status_code == 200 and approved.json['approved'] is True
    assert row.TrangThai is True
    # Owner may not self-approve and any edit invalidates the prior approval.
    payload = {'name': 'A+' if section == 'blood-groups' else 'Synthetic Changed', 'verified': True, 'priority': True,
               'start_date': datetime.now(timezone.utc).date().isoformat(), 'image_ref': ''}
    result = client.put(f'{PREFIX}/account/usages/{bracelet.MaSuDung}/{section}/{rid}', headers=customers[0][1], json=payload)
    assert result.status_code == 200 and result.json['verified'] is False
    assert client.put(path, headers=manager, json={'approved': True, 'version': approved.json['version']}).status_code == 409
    fresh = client.get(path, headers=manager).json
    result = client.put(path, headers=manager, json={'approved': True, 'version': fresh['version']})
    assert result.status_code == 200
    bracelet.ChiaSeCongKhai = True
    db.session.commit()
    public = lookup(client, bracelet.Token).json
    public_key = {'blood-groups': 'blood_groups', 'conditions': 'conditions', 'medications': 'medications'}[section]
    assert any(item['name'] == payload['name'] and item['verified'] for item in public[public_key])
    withdrawn = client.put(path, headers=manager, json={'approved': False, 'version': result.json['version']})
    assert withdrawn.status_code == 200 and row.TrangThai is False
    assert bracelet.ChiaSeCongKhai is True


def test_review_filters_counts_and_nonmedical_sections(client, bracelet, manager):
    path = f'{PREFIX}/admin/medical-reviews'
    result = client.get(path, headers=manager, query_string={'section': 'blood-groups', 'q': f'#{bracelet.MaSuDung}', 'status': 'pending'})
    assert result.status_code == 200 and result.json['total'] == 1
    assert set(result.json['pending_counts']) == set(MODELS)
    assert client.get(path, headers=manager, query_string={'section': 'contacts'}).status_code == 404
    assert client.get(path, headers=manager, query_string={'status': 'unknown'}).status_code == 400
    assert client.get(path, headers=manager, query_string={'q': 'x' * 101}).status_code == 400
    assert client.get(path, headers=manager, query_string={'q': '%'}).json['total'] == 0
    assert client.get(path, headers=manager, query_string={'q': 'no matching wearer'}).json['total'] == 0
    assert client.get(path + '/blood-groups/999999', headers=manager).status_code == 404


def test_private_proof_is_signed_for_actual_owner_not_reviewer(app, client, customers, bracelet, manager, monkeypatch):
    from app.routes import medical_review_routes
    row = db.session.scalar(db.select(NhomMau).where(NhomMau.MaSuDung == bracelet.MaSuDung))
    calls = []
    def preview(reference, user_id, usage_id):
        calls.append((user_id, usage_id))
        return 'https://example.invalid/private-proof'
    monkeypatch.setattr(medical_review_routes, 'image_preview', preview)
    path = f'{PREFIX}/admin/medical-reviews/blood-groups/{row.MaNhomMau}'
    detail = client.get(path, headers=manager)
    assert detail.status_code == 200
    assert calls == [(customers[0][0]['id'], bracelet.MaSuDung)]
    assert detail.json['image_url'] == 'https://example.invalid/private-proof'
    assert client.put(path, headers=manager, json={'approved': 'true', 'version': detail.json['version']}).status_code == 400


def test_changed_wearer_requires_rechecking_before_approval(app, client, customers, bracelet, manager):
    row = db.session.scalar(db.select(NhomMau).where(NhomMau.MaSuDung == bracelet.MaSuDung))
    path = f'{PREFIX}/admin/medical-reviews/blood-groups/{row.MaNhomMau}'
    original = client.get(path, headers=manager).json
    assert client.put(f'{PREFIX}/account/usages/{bracelet.MaSuDung}', headers=customers[0][1], json={'wearer_name': 'Synthetic Updated Wearer'}).status_code == 200
    assert client.put(path, headers=manager, json={'approved': True, 'version': original['version']}).status_code == 409
    assert row.TrangThai is False
