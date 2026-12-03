const actions = { sandbox: 'https://pay-sandbox.sepay.vn/v1/checkout/init', production: 'https://pay.sepay.vn/v1/checkout/init' }
const orderedNames = ['order_amount', 'merchant', 'currency', 'operation', 'order_description', 'order_invoice_number', 'customer_id', 'payment_method', 'success_url', 'error_url', 'cancel_url', 'lang', 'signature']

export function validateSePayForm(form, expectedEnvironment, expectedAmount) {
  if (!form || form.environment !== expectedEnvironment || form.action !== actions[expectedEnvironment] || form.method !== 'POST' || form.amount !== expectedAmount || !Array.isArray(form.fields)) throw new Error('Thông tin thanh toán vừa thay đổi hoặc không hợp lệ. Hãy tải lại trước khi tiếp tục.')
  let previous = -1
  const values = new Map()
  for (const field of form.fields) {
    const position = orderedNames.indexOf(field.name)
    if (position < 0 || position <= previous || typeof field.value !== 'string') throw new Error('Biểu mẫu SePay không đúng định dạng.')
    previous = position; values.set(field.name, field.value)
  }
  if (values.get('order_amount') !== String(expectedAmount) || values.get('currency') !== 'VND' || values.get('operation') !== 'PURCHASE' || values.get('payment_method') !== 'BANK_TRANSFER' || !values.get('merchant') || !values.get('order_invoice_number') || !values.get('signature')) throw new Error('Biểu mẫu SePay không khớp hóa đơn.')
  return form
}
