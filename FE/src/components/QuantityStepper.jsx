import Icon from './Icon'

export default function QuantityStepper({ id, value, onChange, onCommit, disabled = false, label = 'Số lượng vòng', min = 1, max = 999 }) {
  const numeric = Number(value)
  function changeBy(amount) {
    const current = Number.isInteger(numeric) && value !== '' ? numeric : min - amount
    const next = Math.min(max, Math.max(min, current + amount))
    onChange(next)
    onCommit?.(next)
  }

  return (
    <div className="quantity-stepper" role="group" aria-label={label}>
      <button type="button" disabled={disabled || (value !== '' && numeric <= min)} aria-label={`Giảm ${label.toLowerCase()}`} onClick={() => changeBy(-1)}><Icon name="minus" size={17} /></button>
      <input id={id} name="quantity" type="number" inputMode="numeric" min={min} max={max} step="1" required autoComplete="off" value={value} onChange={(event) => onChange(event.target.value)} disabled={disabled} aria-label={label} />
      <button type="button" disabled={disabled || (value !== '' && numeric >= max)} aria-label={`Tăng ${label.toLowerCase()}`} onClick={() => changeBy(1)}><Icon name="plus" size={17} /></button>
    </div>
  )
}
