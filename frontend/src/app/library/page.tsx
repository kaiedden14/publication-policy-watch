"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, Search, X } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { AddDocumentsDialog } from "@/components/add-documents-dialog";
import { PriorityBadge, StatusBadge } from "@/components/badges";
import {
  Button,
  Card,
  EmptyState,
  ErrorState,
  Input,
  Select,
  Skeleton,
} from "@/components/ui";
import { api } from "@/lib/api";
import type { DocumentFilters } from "@/lib/types";

export default function LibraryPage() {
  const qc = useQueryClient();
  const [filters, setFilters] = useState<DocumentFilters>({});

  const meta = useQuery({ queryKey: ["meta"], queryFn: api.getMeta });
  const docs = useQuery({
    queryKey: ["documents", filters],
    queryFn: () => api.listDocuments(filters),
    refetchInterval: (q) =>
      q.state.data?.items.some((d) => d.status === "processing") ? 2500 : false,
  });

  const review = useMutation({
    mutationFn: ({ id, action }: { id: string; action: "approve" | "reject" }) =>
      action === "approve" ? api.approveDocument(id) : api.rejectDocument(id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["documents"] });
      qc.invalidateQueries({ queryKey: ["stats"] });
    },
  });

  function set(key: keyof DocumentFilters, value: string) {
    setFilters((f) => ({ ...f, [key]: value || undefined }));
  }

  const hasFilters = Object.values(filters).some(Boolean);

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-semibold text-ink">Document library</h1>
          <p className="text-sm text-muted">
            {docs.data ? `${docs.data.total} document(s)` : "All processed publications"}
          </p>
        </div>
        <AddDocumentsDialog />
      </div>

      <Card className="p-4">
        <div className="flex flex-col gap-3">
          <div className="relative">
            <Search className="absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted" />
            <Input className="pl-9" placeholder="Search title, summary, key points…"
              value={filters.q ?? ""} onChange={(e) => set("q", e.target.value)} />
          </div>
          <div className="grid grid-cols-2 gap-2 sm:grid-cols-3 lg:grid-cols-6">
            <Select value={filters.regulator ?? ""} onChange={(e) => set("regulator", e.target.value)}>
              <option value="">All sources</option>
              {meta.data?.sources.map((s) => <option key={s} value={s}>{s}</option>)}
            </Select>
            <Select value={filters.theme ?? ""} onChange={(e) => set("theme", e.target.value)}>
              <option value="">All themes</option>
              {meta.data?.themes.map((s) => <option key={s} value={s}>{s}</option>)}
            </Select>
            <Select value={filters.segment ?? ""} onChange={(e) => set("segment", e.target.value)}>
              <option value="">All segments</option>
              {meta.data?.segments.map((s) => <option key={s} value={s}>{s}</option>)}
            </Select>
            <Select value={filters.quarter ?? ""} onChange={(e) => set("quarter", e.target.value)}>
              <option value="">All quarters</option>
              {meta.data?.quarters.map((s) => <option key={s} value={s}>{s}</option>)}
            </Select>
            <Select value={filters.priority ?? ""} onChange={(e) => set("priority", e.target.value)}>
              <option value="">Any priority</option>
              {meta.data?.priorities.map((s) => <option key={s} value={s}>{s}</option>)}
            </Select>
            <Select value={filters.status ?? ""} onChange={(e) => set("status", e.target.value)}>
              <option value="">Any status</option>
              {meta.data?.statuses.map((s) => <option key={s} value={s}>{s}</option>)}
            </Select>
          </div>
          {hasFilters ? (
            <button onClick={() => setFilters({})}
              className="self-start text-xs text-accent hover:underline cursor-pointer">
              Clear filters
            </button>
          ) : null}
        </div>
      </Card>

      {docs.isLoading ? (
        <div className="space-y-2">{Array.from({ length: 5 }).map((_, i) => <Skeleton key={i} className="h-14" />)}</div>
      ) : docs.isError ? (
        <ErrorState message={(docs.error as Error).message} onRetry={() => docs.refetch()} />
      ) : docs.data && docs.data.items.length === 0 ? (
        <EmptyState title={hasFilters ? "No matching documents" : "No documents yet"}
          description={hasFilters
            ? "Try clearing or changing the filters."
            : "Use “Add documents” to bring in publications by URL or file."} />
      ) : (
        <Card className="overflow-hidden">
          <table className="w-full text-sm">
            <thead className="border-b border-border bg-bg/60 text-left text-xs text-muted">
              <tr>
                <th className="px-4 py-2.5 font-medium">Publication</th>
                <th className="px-4 py-2.5 font-medium">Source</th>
                <th className="px-4 py-2.5 font-medium">Date</th>
                <th className="px-4 py-2.5 font-medium">Priority</th>
                <th className="px-4 py-2.5 font-medium">Status</th>
                <th className="px-4 py-2.5" />
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {docs.data?.items.map((d) => (
                <tr key={d.id} className="hover:bg-bg/50">
                  <td className="max-w-xs px-4 py-3">
                    <Link href={`/document/${d.id}`}
                      className="line-clamp-1 font-medium text-ink hover:text-accent">
                      {d.title}
                    </Link>
                    <p className="line-clamp-1 text-xs text-muted">{d.sub_theme}</p>
                  </td>
                  <td className="px-4 py-3 text-ink-soft">{d.source_org}</td>
                  <td className="px-4 py-3 text-muted">{d.date_published || "—"}</td>
                  <td className="px-4 py-3">
                    {d.status === "published" || d.status === "pending"
                      ? <PriorityBadge priority={d.priority} /> : <span className="text-muted">—</span>}
                  </td>
                  <td className="px-4 py-3"><StatusBadge status={d.status} /></td>
                  <td className="px-4 py-3 text-right">
                    {d.status === "pending" ? (
                      <div className="flex justify-end gap-1.5">
                        <Button size="sm" variant="outline" disabled={review.isPending}
                          onClick={() => review.mutate({ id: d.id, action: "approve" })}>
                          <Check className="size-3.5" /> Approve
                        </Button>
                        <Button size="sm" variant="danger" disabled={review.isPending}
                          onClick={() => review.mutate({ id: d.id, action: "reject" })}>
                          <X className="size-3.5" />
                        </Button>
                      </div>
                    ) : null}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
    </div>
  );
}
