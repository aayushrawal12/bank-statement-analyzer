import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Card } from './ui'
import { money, monthName } from '../lib/format'

export default function MonthlyChart({ monthly }) {
  const data = monthly.map((m) => ({ ...m, name: monthName(m.month) }))
  return (
    <Card title="Income vs spend per month">
      <div className="h-64">
        <ResponsiveContainer>
          <BarChart data={data} margin={{ left: 10 }}>
            <CartesianGrid strokeDasharray="3 3" vertical={false} />
            <XAxis dataKey="name" tick={{ fontSize: 12 }} />
            <YAxis tickFormatter={(v) => `₹${Math.round(v / 1000)}k`} tick={{ fontSize: 12 }} />
            <Tooltip formatter={(v) => money(v)} />
            <Legend />
            <Bar dataKey="income" name="Income" fill="#0f766e" radius={[4, 4, 0, 0]} />
            <Bar dataKey="spend" name="Spend" fill="#f59e0b" radius={[4, 4, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </Card>
  )
}
