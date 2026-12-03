import test from 'node:test'
import assert from 'node:assert/strict'
import { validateSePayForm } from '../src/sepayForm.js'

const valid = () => ({ action: 'https://pay-sandbox.sepay.vn/v1/checkout/init', method: 'POST', environment: 'sandbox', amount: 10000,
  fields: Object.entries({ order_amount: '10000', merchant: 'Synthetic', currency: 'VND', operation: 'PURCHASE', order_description: 'Synthetic', order_invoice_number: 'Synthetic', payment_method: 'BANK_TRANSFER', lang: 'vi', signature: 'synthetic' }).map(([name, value]) => ({ name, value })) })

test('SePay accepts ordered official form with expected amount/environment', () => {
  const form = valid()
  assert.equal(validateSePayForm(form, 'sandbox', 10000), form)
})
test('SePay rejects wrong action, environment, amount, duplicate or reordered fields', () => {
  for (const patch of [{ action: 'https://invalid.example' }, { environment: 'production' }, { amount: 1 }, { method: 'GET' }]) {
    assert.throws(() => validateSePayForm({ ...valid(), ...patch }, 'sandbox', 10000))
  }
  const duplicate = valid(); duplicate.fields.push(duplicate.fields[0])
  assert.throws(() => validateSePayForm(duplicate, 'sandbox', 10000))
  const reordered = valid(); reordered.fields.reverse()
  assert.throws(() => validateSePayForm(reordered, 'sandbox', 10000))
  const mismatch = valid(); mismatch.fields[0].value = '1'
  assert.throws(() => validateSePayForm(mismatch, 'sandbox', 10000))
})
