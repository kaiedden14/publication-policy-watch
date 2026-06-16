import { AlertTriangle, CheckCircle2, Clock, Loader2, XCircle } from "lucide-react";
import { Badge } from "@/components/ui";
import type { DocStatus, Priority } from "@/lib/types";

export function StatusBadge({ status }: { status: DocStatus }) {
  switch (status) {
    case "published":
      return <Badge tone="ok"><CheckCircle2 className="size-3" /> Published</Badge>;
    case "pending":
      return <Badge tone="accent"><Clock className="size-3" /> Pending review</Badge>;
    case "processing":
      return <Badge tone="info"><Loader2 className="size-3 animate-spin" /> Processing</Badge>;
    case "failed":
      return <Badge tone="danger"><AlertTriangle className="size-3" /> Failed</Badge>;
    case "rejected":
      return <Badge tone="neutral"><XCircle className="size-3" /> Rejected</Badge>;
    default:
      return <Badge tone="neutral">{status}</Badge>;
  }
}

export function PriorityBadge({ priority }: { priority: Priority }) {
  const tone = priority === "High" ? "danger" : priority === "Medium" ? "warn" : "neutral";
  return <Badge tone={tone}>{priority} priority</Badge>;
}
