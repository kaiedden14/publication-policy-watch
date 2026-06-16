"use client";

import { useQuery } from "@tanstack/react-query";
import { GitBranch, Sparkles } from "lucide-react";
import Link from "next/link";
import { Badge, Card, EmptyState, ErrorState, Skeleton } from "@/components/ui";
import { PriorityBadge } from "@/components/badges";
import { api } from "@/lib/api";

export default function TimelinePage() {
  const { data, isLoading, isError, error, refetch } = useQuery({
    queryKey: ["timeline"],
    queryFn: api.getTimeline,
  });

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-semibold text-ink">Regulatory timeline</h1>
        <p className="text-sm text-muted">
          How policy moved quarter to quarter. <span className="text-accent">New</span> marks a
          fresh thread; <span className="text-ink-soft">Continues</span> links to earlier related
          publications.
        </p>
      </div>

      {isLoading ? (
        <div className="space-y-3">{Array.from({ length: 4 }).map((_, i) => <Skeleton key={i} className="h-24" />)}</div>
      ) : isError ? (
        <ErrorState message={(error as Error).message} onRetry={() => refetch()} />
      ) : data && data.quarters.length === 0 ? (
        <EmptyState title="Nothing on the timeline yet"
          description="Publish documents to see how regulation changes over time." />
      ) : (
        <div className="space-y-8">
          {data?.quarters.map((q) => (
            <section key={q.quarter}>
              <div className="mb-3 flex items-center gap-3">
                <h2 className="text-sm font-semibold text-ink">{q.quarter}</h2>
                <div className="h-px flex-1 bg-border" />
              </div>

              {q.months.map((m) => (
                <div key={m.month} className="mb-5">
                  <p className="mb-2 text-xs font-medium uppercase tracking-wide text-muted">
                    {m.label}
                  </p>
                  <div className="ml-2 space-y-3 border-l-2 border-border pl-5">
                    {m.documents.map((d) => (
                      <Card key={d.id} className="relative p-4">
                        <span className="absolute -left-[27px] top-5 size-3 rounded-full border-2 border-surface bg-accent" />
                        <div className="flex flex-wrap items-start justify-between gap-2">
                          <Link href={`/document/${d.id}`}
                            className="font-medium text-ink hover:text-accent">
                            {d.title}
                          </Link>
                          {d.change === "new" ? (
                            <Badge tone="accent"><Sparkles className="size-3" /> New thread</Badge>
                          ) : (
                            <Badge tone="neutral"><GitBranch className="size-3" /> Continues</Badge>
                          )}
                        </div>
                        <p className="mt-1 text-xs text-muted">
                          {d.source_org} · {d.sub_theme}
                        </p>
                        <p className="mt-2 line-clamp-2 text-sm text-ink-soft">{d.key_summary}</p>
                        <div className="mt-2 flex items-center gap-2">
                          <PriorityBadge priority={d.priority} />
                          {d.related_ids.length ? (
                            <span className="text-xs text-muted">
                              {d.related_ids.length} earlier related
                            </span>
                          ) : null}
                        </div>
                      </Card>
                    ))}
                  </div>
                </div>
              ))}
            </section>
          ))}
        </div>
      )}
    </div>
  );
}
