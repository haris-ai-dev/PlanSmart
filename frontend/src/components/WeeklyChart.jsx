import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

export default function WeeklyChart({ data, height = 240 }) {
  return (
    <div style={{ height }}>
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 8, right: 8, left: -20, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#dce1e7" vertical={false} />
          <XAxis dataKey="day" tick={{ fontSize: 12, fill: "#5b6876" }} axisLine={false} tickLine={false} />
          <YAxis tick={{ fontSize: 12, fill: "#5b6876" }} axisLine={false} tickLine={false} unit="h" />
          <Tooltip cursor={{ fill: "#f2f4f6" }} formatter={(v) => `${v} h`} />
          <Legend iconType="square" wrapperStyle={{ fontSize: 12 }} />
          <Bar dataKey="hours" name="Studied" fill="#0f6b63" radius={[3, 3, 0, 0]} />
          <Bar dataKey="target" name="Target" fill="#cbd5e1" radius={[3, 3, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
