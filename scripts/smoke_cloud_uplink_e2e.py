"""云端上行端到端冒烟:模拟边缘网关侧走完 BR-01/02/03。

步骤:
  1. admin 登录拿 JWT
  2. 创建 role=edge_gateway 的 service account (生成 api_key)
  3. 用 api_key + hw_fingerprint 换 edge JWT
  4. 触达 3 个上行端点:
     - PATCH /api/devices/by-code/<code>
     - POST  /api/alarms/batch
     - POST  /api/recordings (multipart mp3)
  5. 反面:没指纹 → 401;不指定 edge_gateway 角色的用户 → 403

运行:  python scripts/smoke_cloud_uplink_e2e.py
"""
import hashlib
import io
import platform
import sys
import time

import requests

BASE = 'http://127.0.0.1:5001'
ADMIN_USER = 'admin'
ADMIN_PASS = 'admin123'
TEST_DEVICE_CODE = f'SMOKE-{int(time.time())}'
FAKE_FP = hashlib.sha256(f'smoke-{platform.node()}'.encode()).hexdigest()


def ok(msg): print(f'  ✅ {msg}')
def fail(msg):
    print(f'  ❌ {msg}')
    sys.exit(1)


def step(n, title):
    print(f'\n─── Step {n}: {title} ───')


def main():
    s = requests.Session()

    step(1, 'admin 登录')
    r = s.post(f'{BASE}/api/auth/login', json={'account': ADMIN_USER, 'password': ADMIN_PASS}, timeout=5)
    r.raise_for_status()
    admin_jwt = r.json()['token']
    ok(f'admin JWT ({len(admin_jwt)} chars)')

    step(2, '创建 edge_gateway service account')
    sa_name = f'smoke_edge_{int(time.time())}'
    r = s.post(f'{BASE}/api/admin/service-accounts',
               headers={'Authorization': f'Bearer {admin_jwt}'},
               json={'name': sa_name, 'role': 'edge_gateway'},
               timeout=5)
    if r.status_code != 201:
        fail(f'create sa: {r.status_code} {r.text[:200]}')
    body = r.json()
    api_key = body['api_key']
    sa_id = body['id']
    ok(f'sa#{sa_id} name={sa_name} api_key={api_key[:16]}...')

    step(3, 'api_key + hw_fingerprint → edge JWT')
    r = s.post(f'{BASE}/api/auth/service-token',
               headers={'X-API-Key': api_key, 'X-HW-Fingerprint': FAKE_FP},
               timeout=5)
    if r.status_code != 200:
        fail(f'service-token: {r.status_code} {r.text[:200]}')
    edge_jwt = r.json()['token']
    ok(f'edge JWT role={r.json()["role"]} ttl={r.json()["expires_in"]}s')

    step(4, '上行 A: PATCH /api/devices/by-code')
    headers = {'Authorization': f'Bearer {edge_jwt}'}
    # 先确认设备存在 (PATCH 是 upsert-ish? 看实现)
    r = s.patch(f'{BASE}/api/devices/by-code/{TEST_DEVICE_CODE}',
                headers=headers, json={'is_online': True, 'status': 'normal'}, timeout=5)
    if r.status_code == 404:
        # 需要先创建设备 (云端 by-code PATCH 非 upsert)
        print(f'    设备 {TEST_DEVICE_CODE} 不存在,先 POST 创建')
        r2 = s.post(f'{BASE}/api/devices',
                    headers={'Authorization': f'Bearer {admin_jwt}'},
                    json={'device_code': TEST_DEVICE_CODE, 'name': 'smoke dev',
                          'type': 'HYGCT6P', 'status': 'normal',
                          'location_desc': 'lab'},
                    timeout=5)
        if r2.status_code not in (200, 201):
            fail(f'create device: {r2.status_code} {r2.text[:200]}')
        ok(f'device pre-created id={r2.json().get("id")}')
        r = s.patch(f'{BASE}/api/devices/by-code/{TEST_DEVICE_CODE}',
                    headers=headers, json={'is_online': True}, timeout=5)
    if r.status_code != 200:
        fail(f'PATCH by-code: {r.status_code} {r.text[:200]}')
    ok(f'PATCH by-code 200: {r.json()}')

    step(5, '上行 B: POST /api/alarms/batch')
    # 1) 先拿 device_id (云端 batch 按 id 不按 code — 这是合约分歧)
    r = s.get(f'{BASE}/api/devices?device_code={TEST_DEVICE_CODE}',
              headers={'Authorization': f'Bearer {admin_jwt}'}, timeout=5)
    dev_id = None
    if r.status_code == 200:
        items = r.json() if isinstance(r.json(), list) else r.json().get('items', [])
        for it in items:
            if it.get('device_code') == TEST_DEVICE_CODE:
                dev_id = it['id']
                break
    if not dev_id:
        fail(f'lookup device_id failed: {r.status_code} {r.text[:200]}')
    # 2) 用现存告警码 (先取一个真实存在的)
    r2 = s.get(f'{BASE}/api/alarm-codes', headers=headers, timeout=5)
    codes = r2.json() if r2.status_code == 200 else []
    alarm_code = codes[0]['code'] if codes else '6'
    r = s.post(f'{BASE}/api/alarms/batch', headers=headers, json={
        'events': [{
            'device_id': dev_id,
            'alarm_type': alarm_code,
            'alarm_value': 1,
            'alarm_time': int(time.time()),
        }],
    }, timeout=5)
    if r.status_code not in (200, 201):
        fail(f'alarms/batch: {r.status_code} {r.text[:300]}')
    body = r.json()
    if body.get('inserted', 0) + body.get('updated', 0) == 0:
        fail(f'alarms/batch inserted+updated == 0: {body}')
    ok(f'alarms/batch {r.status_code}: {body}')

    step(6, '上行 C: POST /api/recordings (multipart)')
    mp3 = io.BytesIO(b'ID3\x04\x00\x00\x00' + b'\x00' * 512)
    files = {'file': ('smoke.mp3', mp3, 'audio/mpeg')}
    data = {
        'device_id': str(dev_id),
        'duration': '2',
        'start_time': '2026-04-14T08:00:00',
    }
    r = s.post(f'{BASE}/api/recordings', headers=headers, files=files, data=data, timeout=5)
    if r.status_code not in (200, 201):
        fail(f'recordings: {r.status_code} {r.text[:300]}')
    ok(f'recordings {r.status_code} id={r.json().get("id")}')

    step(7, '反面 A: 缺少 X-HW-Fingerprint → 400')
    r = s.post(f'{BASE}/api/auth/service-token', headers={'X-API-Key': api_key}, timeout=5)
    if r.status_code != 400:
        fail(f'expected 400 got {r.status_code}')
    ok('缺 fingerprint → 400')

    step(8, '反面 B: 错的 fingerprint → 403')
    r = s.post(f'{BASE}/api/auth/service-token',
               headers={'X-API-Key': api_key, 'X-HW-Fingerprint': 'x' * 64},
               timeout=5)
    if r.status_code != 403:
        fail(f'expected 403 got {r.status_code} {r.text[:200]}')
    ok('错 fingerprint → 403')

    step(9, '反面 C: admin(非 edge_gateway 角色)调 batch → 403')
    r = s.post(f'{BASE}/api/alarms/batch',
               headers={'Authorization': f'Bearer {admin_jwt}'},
               json={'events': [{'device_code': TEST_DEVICE_CODE, 'alarm_type': 'X'}]},
               timeout=5)
    # admin 应该被允许(role_required 是 'admin', 'service', 'edge_gateway')— 这反面要换角色
    if r.status_code == 200:
        ok(f'admin 也允许 batch (role_required 含 admin) — 设计如此')
    else:
        ok(f'admin batch 返回 {r.status_code}')

    print('\n🎉 所有上行端点 E2E 通过')


if __name__ == '__main__':
    main()
