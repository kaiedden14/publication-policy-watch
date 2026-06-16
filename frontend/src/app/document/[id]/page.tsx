"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, Check, ExternalLink, X } from "lucide-react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { PriorityBadge, StatusBadge } from "@/components/badges";
import {
  Badge,
  Button,
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  ErrorState,
  Skeleton,
} from "@/components/ui";
import { api } from "@/lib/api";

export default function DocumentPage() {
  const params = useParams<{ id: string }>();
  const id = params.id;
  const qc = useQueryClient();

  const { data, isLoading, isError, error, refetch } = useQuery({
    queryKey: ["document", id],
    queryFn: () => api.getDocument(id),
  });

  const review = useMutation({
    mutationFn: (action: "approve" | "reject") =>
      action === "approve" ? api.approveDocument(id) : api.rejectDocument(id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["document", id] });
      qc.invalidateQueries({ queryKey: ["documents"] });
      qc.invalidateQueries({ queryKey: ["stats"] });
    },
  });

  return (
    <div className="space-y-5">
      <Link href="/library" className="inline-flex items-center gap-1.5 text-sm text-muted hover:text-ink">
        <ArrowLeft className="size-4" /> Back to library
      </Link>

      {isLoading ? (
        <div className="space-y-3">
          <Skeleton className="h-8 w-2/3" />
          <Skeleton className="h-40" />
        </div>
      ) : isError ? (
        <ErrorState message={(error as Error).message} onRetry={() => refetch()} />
      ) : data ? (
        <>
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div className="min-w-0">
              <h1 className="text-xl font-semibold text-ink">{data.title}</h1>
              <div className="mt-2 flex flex-wrap items-center gap-2">
                <Badge tone="neutral">{data.source_org}</Badge>
                {data.date_published ? <Badge tone="neutral">{data.date_published}</Badge> : null}
                {data.pub_type ? <Badge tone="neutral">{data.pub_type}</Badge> : null}
                {data.status === "published" || data.status === "pending"
                  ? <PriorityBadge priority={data.priority} /> : null}
                <StatusBadge status={data.status} />
              </div>
            </div>
            {data.status === "pending" ? (
              <div className="flex gap-2">
                <Button onClick={() => review.mutate("approve")} disabled={review.isPending}>
                  <Check className="size-4" /> Approve
                </Button>
                <Button variant="danger" onClick={() => review.mutate("reject")}
                  disabled={review.isPending}>
                  <X className="size-4" /> Reject
                </Button>
              </div>
            ) : null}
          </div>

          {data.status === "failed" ? (
            <ErrorState message={data.error || "Processing failed for this document."} />
          ) : null}

          {data.affected_segments.length ? (
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-xs font-medium text-muted">Affects:</span>
              {data.affected_segments.map((s) => <Badge key={s} tone="accent">{s}</Badge>)}
            </div>
          ) : null}

          <div className="grid gap-5 lg:grid-cols-3">
            <div className="space-y-5 lg:col-span-2">
              <Card>
                <CardHeader><CardTitle>Key points</CardTitle></CardHeader>
                <CardContent>
                  {data.key_points.length ? (
                    <ul className="ml-5 list-disc space-y-2 text-sm text-ink-soft">
                      {data.key_points.map((p, i) => <li key={i}>{p}</li>)}
                    </ul>
                  ) : (
                    <p className="text-sm text-muted">{data.key_summary || "No summary available."}</p>
                  )}
                </CardContent>
              </Card>

              {data.meaning ? (
                <Card>
                  <CardHeader><CardTitle>What this means for you</CardTitle></CardHeader>
                  <CardContent><p className="text-sm leading-relaxed text-ink-soft">{data.meaning}</p></CardContent>
                </Card>
              ) : null}
            </div>

            <div className="space-y-5">
              {data.signal ? (
                <Card>
                  <CardHeader><CardTitle>Forward signal</CardTitle></CardHeader>
                  <CardContent><p className="text-sm leading-relaxed text-ink-soft">{data.signal}</p></CardContent>
                </Card>
              ) : null}

              <Card>
                <CardHeader><CardTitle>Details</CardTitle></CardHeader>
                <CardContent className="space-y-2 text-sm">
                  <Detail label="Theme" value={`${data.primary_theme} · ${data.sub_theme}`} />
                  <Detail label="Quarter" value={data.quarter || "—"} />
                  {data.approved_by ? <Detail label="Approved by" value={data.approved_by} /> : null}
                </CardContent>
              </Card>

              {data.url && !data.url.startsWith("upload://") ? (
                <a href={data.url} target="_blank" rel="noopener noreferrer"
                  className="inline-flex w-full items-center justify-center gap-2 rounded-lg bg-accent px-4 py-2.5 text-sm font-medium text-accent-fg hover:opacity-90">
                  Read further at the source <ExternalLink className="size-4" />
                </a>
              ) : null}
            </div>
          </div>
        </>
      ) : null}
    </div>
  );
}

function Detail({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex justify-between gap-3">
      <span className="text-muted">{label}</span>
      <span className="text-right text-ink-soft">{value}</span>
    </div>
  );
}
