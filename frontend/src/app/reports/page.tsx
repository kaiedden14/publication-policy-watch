"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Download, FileText, Loader2, Trash2 } from "lucide-react";
import { useState } from "react";
import { Markdown } from "@/components/markdown";
import type { Report } from "@/lib/types";
import {
  Badge,
  Button,
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  EmptyState,
  ErrorState,
  Select,
  Skeleton,
} from "@/components/ui";
import { api } from "@/lib/api";

const NOW = new Date();

export default function ReportsPage() {
  const qc = useQueryClient();
  const [year, setYear] = useState(NOW.getFullYear());
  const [quarter, setQuarter] = useState(Math.floor(NOW.getMonth() / 3) + 1);
  const [selected, setSelected] = useState<string | null>(null);

  const reports = useQuery({
    queryKey: ["reports"],
    queryFn: api.listReports,
    refetchInterval: (q) =>
      q.state.data?.some((r) => r.status === "generating") ? 2500 : false,
  });

  const selectedReport = useQuery({
    queryKey: ["report", selected],
    queryFn: () => api.getReport(selected as string),
    enabled: !!selected,
    refetchInterval: (q) => (q.state.data?.status === "generating" ? 2500 : false),
  });

  const generate = useMutation({
    mutationFn: () => api.createReport(year, quarter),
    onSuccess: (r) => {
      setSelected(r.id);
      qc.invalidateQueries({ queryKey: ["reports"] });
    },
  });

  const remove = useMutation({
    mutationFn: (id: string) => api.deleteReport(id),
    onSuccess: (_data, id) => {
      if (selected === id) setSelected(null);
      qc.invalidateQueries({ queryKey: ["reports"] });
    },
  });

  function handleDelete(r: Report) {
    if (window.confirm(`Delete the Q${r.quarter} ${r.year} report? This cannot be undone.`)) {
      remove.mutate(r.id);
    }
  }

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-semibold text-ink">Quarterly reports</h1>
        <p className="text-sm text-muted">
          Synthesise a quarter&rsquo;s published documents into a claim-led report. Generation runs
          the agent — it only starts when you click Generate.
        </p>
      </div>

      <Card>
        <CardContent className="flex flex-wrap items-end gap-3 p-4">
          <div>
            <label className="mb-1 block text-xs font-medium text-ink-soft">Year</label>
            <Select className="w-28" value={year} onChange={(e) => setYear(Number(e.target.value))}>
              {[NOW.getFullYear(), NOW.getFullYear() - 1].map((y) => (
                <option key={y} value={y}>{y}</option>
              ))}
            </Select>
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-ink-soft">Quarter</label>
            <Select className="w-28" value={quarter} onChange={(e) => setQuarter(Number(e.target.value))}>
              {[1, 2, 3, 4].map((q) => <option key={q} value={q}>Q{q}</option>)}
            </Select>
          </div>
          <Button onClick={() => generate.mutate()} disabled={generate.isPending}>
            {generate.isPending ? <Loader2 className="size-4 animate-spin" /> : <FileText className="size-4" />}
            Generate report
          </Button>
          {generate.isError ? (
            <span className="text-xs text-danger">{(generate.error as Error).message}</span>
          ) : null}
        </CardContent>
      </Card>

      <div className="grid gap-5 lg:grid-cols-3">
        <Card className="lg:col-span-1">
          <CardHeader><CardTitle>Generated reports</CardTitle></CardHeader>
          <CardContent className="space-y-2">
            {reports.isLoading ? (
              <Skeleton className="h-20" />
            ) : reports.isError ? (
              <ErrorState message={(reports.error as Error).message} onRetry={() => reports.refetch()} />
            ) : reports.data && reports.data.length === 0 ? (
              <p className="text-sm text-muted">No reports yet. Generate one above.</p>
            ) : (
              reports.data?.map((r) => (
                <div key={r.id}
                  className={`flex w-full items-center gap-1 rounded-lg border px-3 py-2 text-sm ${selected === r.id ? "border-accent bg-accent-soft" : "border-border hover:bg-bg"}`}>
                  <button onClick={() => setSelected(r.id)}
                    className="flex flex-1 items-center justify-between gap-2 text-left cursor-pointer">
                    <span className="font-medium text-ink">Q{r.quarter} {r.year}</span>
                    {r.status === "generating" ? (
                      <Badge tone="info"><Loader2 className="size-3 animate-spin" /> Generating</Badge>
                    ) : r.status === "failed" ? (
                      <Badge tone="danger">Failed</Badge>
                    ) : (
                      <Badge tone="ok">Ready</Badge>
                    )}
                  </button>
                  <button onClick={() => handleDelete(r)} disabled={remove.isPending}
                    title="Delete report" aria-label={`Delete Q${r.quarter} ${r.year} report`}
                    className="shrink-0 rounded p-1 text-muted hover:bg-bg hover:text-danger disabled:opacity-50 cursor-pointer">
                    <Trash2 className="size-3.5" />
                  </button>
                </div>
              ))
            )}
            {remove.isError ? (
              <p className="text-xs text-danger">{(remove.error as Error).message}</p>
            ) : null}
          </CardContent>
        </Card>

        <Card className="lg:col-span-2">
          <CardContent className="p-6">
            {!selected ? (
              <EmptyState icon={<FileText className="size-6" />} title="No report selected"
                description="Generate a report or pick one from the list to view it here." />
            ) : selectedReport.isLoading ? (
              <Skeleton className="h-72" />
            ) : selectedReport.data?.status === "generating" ? (
              <div className="flex flex-col items-center justify-center gap-2 py-20 text-muted">
                <Loader2 className="size-6 animate-spin text-accent" />
                <p className="text-sm">Synthesising the quarter&rsquo;s documents…</p>
              </div>
            ) : selectedReport.data?.status === "failed" ? (
              <ErrorState message={selectedReport.data.error || "Generation failed."} />
            ) : selectedReport.data ? (
              <div>
                <div className="mb-4 flex items-center justify-between">
                  <h2 className="text-sm font-semibold text-muted">
                    Q{selectedReport.data.quarter} {selectedReport.data.year}
                  </h2>
                  <a href={api.reportPdfUrl(selectedReport.data.id)}
                    className="inline-flex items-center gap-2 rounded-lg border border-border px-3 py-1.5 text-xs font-medium text-ink-soft hover:bg-bg">
                    <Download className="size-3.5" /> Download PDF
                  </a>
                </div>
                <article className="max-w-none">
                  <Markdown content={selectedReport.data.content_md} />
                </article>
              </div>
            ) : null}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
