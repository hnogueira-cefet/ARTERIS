import { LucideIcon } from "lucide-react";

export default function KPICard({
  title,
  value,
  subtitle,
  icon: Icon,
  accent = "emerald",
}: {
  title: string;
  value: string;
  subtitle?: string;
  icon: LucideIcon;
  accent?: "emerald" | "blue" | "amber" | "rose";
}) {
  const colors = {
    emerald: "text-arteris-green bg-arteris-green/10",
    blue: "text-blue-700 bg-blue-100",
    amber: "text-arteris-yellow bg-amber-100",
    rose: "text-rose-700 bg-rose-100",
  };
  return (
    <div className="card">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-sm text-[#474f60]">{title}</p>
          <p className="kpi-value mt-1">{value}</p>
          {subtitle && <p className="mt-1 text-xs text-gray-500">{subtitle}</p>}
        </div>
        <div className={`rounded-lg p-2 ${colors[accent]}`}>
          <Icon size={22} />
        </div>
      </div>
    </div>
  );
}
