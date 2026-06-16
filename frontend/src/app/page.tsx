"use client";

import { useQuery } from "@tanstack/react-query";
import {
  CalendarClock,
  CheckCircle2,
  ClipboardList,
  FileText,
  Layers,
} from "lucide-react";
import Link from "next/link";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { StatusBadge } from "@/components/badges";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  EmptyState,
  ErrorState,
  Skeleton,
} from "@/components/ui";
import { api } from "@/lib/api";

function StatCard({
  label, value, icon, tone = "neutral",
}: {
  label: string; value: number | string; icon: React.ReactNode;
  tone?: "neutral" | "ok" | "accent" | "warn";
}) {
  const ring: Record<string, string> = {
    neutral: "text-muted bg-bg",
    ok: "text-ok bg-green-50",
    accent: "text-accent bg-accent-soft",
    warn: "text-warn bg-amber-50",
  };
  return (
    <Card>
      <CardContent className="flex items-center gap-4 p-5">
        <span className={`flex size-10 items-center justify-center rounded-lg ${ring[tone]}`}>
          {icon}
        </span>
        <div>
          <p className="text-2xl font-semibold text-ink">{value}</p>
          <p className="text-xs text-muted">{label}</p>
        </div>
      </CardContent>
    </Card>
  );
}

export default function DashboardPage() {
  const { data, isLoading, isError, error, refetch } = useQuery({
    queryKey: ["stats"],
    queryFn: api.getStats,
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold text-ink">Overview</h1>
        <p className="text-sm text-muted">
          Regulatory intelligence across UK financial regulators.
        </p>
      </div>

      {isLoading ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {Array.from({ length: 4 }).map((_, i) => (
            <Skeleton key={i} className="h-24" />
          ))}
        </div>
      ) : isError ? (
        <ErrorState message={(error as Error).message} onRetry={() => refetch()} />
      ) : data ? (
        <>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <StatCard label="Documents processed" value={data.total_documents}
              icon={<FileText className="size-5" />} />
            <StatCard label="Published" value={data.published} tone="ok"
              icon={<CheckCircle2 className="size-5" />} />
            <StatCard label="Pending review" value={data.pending_review} tone="accent"
              icon={<ClipboardList className="size-5" />} />
            <StatCard label="Themes flagged" value={data.themes_flagged}
              icon={<Layers className="size-5" />} />
          </div>

          <div className="grid gap-6 lg:grid-cols-3">
            <Card className="lg:col-span-2">
              <CardHeader>
                <CardTitle>Documents by month</CardTitle>
              </CardHeader>
              <CardContent>
                {data.by_month.length === 0 ? (
                  <p className="py-10 text-center text-sm text-muted">No data yet.</p>
                ) : (
                  <ResponsiveContainer width="100%" height={220}>
                    <BarChart data={data.by_month} margin={{ left: -20, top: 4 }}>
                      <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e2e8f0" />
                      <XAxis dataKey="name" tick={{ fontSize: 12, fill: "#64748b" }}
                        axisLine={false} tickLine={false} />
                      <YAxis allowDecimals={false} tick={{ fontSize: 12, fill: "#64748b" }}
                        axisLine={false} tickLine={false} />
                      <Tooltip cursor={{ fill: "#f1f5f9" }} />
                      <Bar dataKey="count" fill="#f47920" radius={[4, 4, 0, 0]} maxBarSize={48} />
                    </BarChart>
                  </ResponsiveContainer>
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <CalendarClock className="size-4 text-warn" /> Upcoming deadlines
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                {data.upcoming_deadlines.length === 0 ? (
                  <p className="text-sm text-muted">No upcoming deadlines detected.</p>
                ) : (
                  data.upcoming_deadlines.slice(0, 5).map((d, i) => (
                    <Link key={i} href={`/document/${d.document_id}`}
                      className="block rounded-lg border border-amber-200 bg-amber-50/60 p-3 hover:bg-amber-50">
                      <p className="text-xs font-semibold text-warn">
                        {new Date(d.date).toLocaleDateString("en-GB",
                          { day: "numeric", month: "long", year: "numeric" })}
                      </p>
                      <p className="mt-0.5 line-clamp-2 text-xs text-ink-soft">{d.label}</p>
                    </Link>
                  ))
                )}
              </CardContent>
            </Card>
          </div>

          <Card>
            <CardHeader>
              <CardTitle>Recent activity</CardTitle>
            </CardHeader>
            <CardContent>
              {data.recent_activity.length === 0 ? (
                <EmptyState title="No documents yet"
                  description="Add publications from the Document library to get started." />
              ) : (
                <ul className="divide-y divide-border">
                  {data.recent_activity.map((a) => (
                    <li key={a.id} className="flex items-center justify-between gap-4 py-2.5">
                      <Link href={`/document/${a.id}`}
                        className="min-w-0 flex-1 truncate text-sm text-ink hover:text-accent">
                        {a.title}
                      </Link>
                      <span className="shrink-0 text-xs text-muted">{a.source_org}</span>
                      <StatusBadge status={a.status} />
                    </li>
                  ))}
                </ul>
              )}
            </CardContent>
          </Card>
        </>
      ) : null}
    </div>
  );
}
