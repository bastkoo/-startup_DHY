import test from 'node:test'
import assert from 'node:assert/strict'
import { usageAlertKey, usageTime } from '../src/usageTime.js'

const now = Date.parse('2026-12-03T08:00:00+07:00')
const day = 86400000

test('warns at exactly 15 days, expires at the precise end time', () => {
  assert.equal(usageTime(new Date(now + 15 * day + 1).toISOString(), now).state, 'active')
  assert.equal(usageTime(new Date(now + 15 * day).toISOString(), now).state, 'expiring')
  assert.equal(usageTime(new Date(now + 15 * day).toISOString(), now).days, 15)
  assert.equal(usageTime(new Date(now + 1).toISOString(), now).days, 1)
  assert.equal(usageTime(new Date(now).toISOString(), now).state, 'expired')
  assert.equal(usageTime(new Date(now - day).toISOString(), now).state, 'expired')
})

test('countdown uses actual duration and treats missing legacy dates honestly', () => {
  assert.equal(usageTime(new Date(now + day + 2 * 3600000 + 3 * 60000 + 4000).toISOString(), now).label, 'Còn 1 ngày 2 giờ 3 phút 4 giây')
  for (const value of [null, '', 'invalid']) assert.equal(usageTime(value, now).state, 'unknown')
})

test('dismissals are distinct per bracelet, expiry, and expired phase', () => {
  const usage = { id: 1, end_date: '2027-01-01T00:00:00Z' }
  const key = usageAlertKey(usage, 'expiring')
  assert.notEqual(key, usageAlertKey({ ...usage, id: 2 }, 'expiring'))
  assert.notEqual(key, usageAlertKey({ ...usage, end_date: '2027-03-01T00:00:00Z' }, 'expiring'))
  assert.notEqual(key, usageAlertKey(usage, 'expired'))
})
