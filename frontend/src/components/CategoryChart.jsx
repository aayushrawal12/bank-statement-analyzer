import { Bar, BarChart, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Card } from './ui'
import { CATEGORY_COLORS, label, money } from '../lib/format'

export default function CategoryChart({ spend }) {
  const data = Object.entries(spend).map(([category, amount]) => ({ category, name: label(category), amount }))
  return (
    <Card title="Where the money goes (whole period)">
      <div style={{ height: Math.max(160, data.length * 32) }}>
        <ResponsiveContainer>
          <BarChart data={data} layout="vertical" margin={{ left: 20 }}>
            <XAxis type="number" tickFormatter={(v) => `₹${Math.round(v / 1000)}k`} tick={{ fontSize: 12 }} />
            <YAxis type="category" dataKey="name" width={120} tick={{ fontSize: 12 }} />
            <Tooltip formatter={(v) => money(v)} />
            <Bar dataKey="amount" name="Spend" radius={[0, 4, 4, 0]}>
              {data.map((d) => <Cell key={d.category} fill={CATEGORY_COLORS[d.category] || '#94a3b8'} />)}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </Card>
  )
}
