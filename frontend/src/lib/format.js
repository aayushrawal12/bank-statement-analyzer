const inr = new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 })

export const money = (n) => (n == null ? '—' : inr.format(n))

export const pct = (n) => (n == null ? '—' : `${Math.round(n * 100)}%`)

export const label = (category) =>
  category
    .toLowerCase()
    .split('_')
    .map((w) => w[0].toUpperCase() + w.slice(1))
    .join(' ')

export const monthName = (yyyyMm) =>
  new Date(`${yyyyMm}-01T00:00:00`).toLocaleString('en-IN', { month: 'short', year: '2-digit' })

export const dateText = (iso) =>
  new Date(`${iso}T00:00:00`).toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' })

// fixed colours so a category looks the same in every chart
export const CATEGORY_COLORS = {
  RENT: '#0f766e', EMI_LOAN: '#b91c1c', FOOD_DINING: '#ea580c', GROCERIES: '#65a30d', SHOPPING: '#7c3aed',
  TRAVEL_TRANSPORT: '#0284c7', UTILITIES_BILLS: '#ca8a04', ENTERTAINMENT: '#db2777', HEALTH: '#059669',
  EDUCATION: '#4f46e5', INSURANCE: '#0891b2', CASH_WITHDRAWAL: '#57534e', FEES_CHARGES: '#9f1239',
  BOUNCE_PENALTY: '#7f1d1d', OTHER: '#94a3b8', TRANSFER: '#64748b',
}
