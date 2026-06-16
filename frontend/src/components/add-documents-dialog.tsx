"use client";

import { useQueryClient } from "@tanstack/react-query";
import { Link2, Plus, Upload, X } from "lucide-react";
import { useRef, useState } from "react";
import { Button, Input } from "@/components/ui";
import { api, ApiError } from "@/lib/api";

function defaultMonth(): string {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}`;
}

export function AddDocumentsDialog() {
  const qc = useQueryClient();
  const [open, setOpen] = useState(false);
  const [mode, setMode] = useState<"urls" | "file">("urls");
  const [month, setMonth] = useState(defaultMonth());
  const [urls, setUrls] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState<string | null>(null);
  const fileRef = useRef<HTMLInputElement>(null);

  function refresh() {
    qc.invalidateQueries({ queryKey: ["documents"] });
    qc.invalidateQueries({ queryKey: ["stats"] });
    qc.invalidateQueries({ queryKey: ["meta"] });
  }

  async function submit() {
    setBusy(true);
    setError(null);
    setDone(null);
    try {
      if (mode === "urls") {
        const list = urls.split("\n").map((u) => u.trim()).filter(Boolean);
        if (!list.length) throw new Error("Paste at least one URL.");
        const res = await api.createDocuments(list, month);
        setDone(
          `Queued ${res.created.length} document(s)` +
            (res.skipped.length ? `, skipped ${res.skipped.length} already present.` : "."),
        );
        setUrls("");
      } else {
        const file = fileRef.current?.files?.[0];
        if (!file) throw new Error("Choose a PDF or HTML file.");
        await api.uploadDocument(file, month);
        setDone("Queued 1 document for processing.");
        if (fileRef.current) fileRef.current.value = "";
      }
      refresh();
    } catch (e) {
      setError(e instanceof ApiError || e instanceof Error ? e.message : "Failed to add.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <Button onClick={() => setOpen(true)}>
        <Plus className="size-4" /> Add documents
      </Button>

      {open ? (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4"
          onClick={() => !busy && setOpen(false)}>
          <div className="w-full max-w-lg rounded-xl border border-border bg-surface shadow-xl"
            onClick={(e) => e.stopPropagation()}>
            <div className="flex items-center justify-between border-b border-border px-5 py-3.5">
              <h2 className="text-sm font-semibold text-ink">Add documents</h2>
              <button onClick={() => !busy && setOpen(false)}
                className="text-muted hover:text-ink cursor-pointer">
                <X className="size-4" />
              </button>
            </div>

            <div className="space-y-4 p-5">
              <p className="text-xs text-muted">
                You choose the sources; the agent reads each one and drafts the summary, key
                points, affected segments and priority. Items wait in review before publishing.
              </p>

              <div className="flex gap-1 rounded-lg bg-bg p-1">
                <button onClick={() => setMode("urls")}
                  className={`flex flex-1 items-center justify-center gap-2 rounded-md py-1.5 text-xs font-medium ${mode === "urls" ? "bg-surface text-ink shadow-sm" : "text-muted"}`}>
                  <Link2 className="size-3.5" /> Paste URLs
                </button>
                <button onClick={() => setMode("file")}
                  className={`flex flex-1 items-center justify-center gap-2 rounded-md py-1.5 text-xs font-medium ${mode === "file" ? "bg-surface text-ink shadow-sm" : "text-muted"}`}>
                  <Upload className="size-3.5" /> Upload file
                </button>
              </div>

              {mode === "urls" ? (
                <textarea value={urls} onChange={(e) => setUrls(e.target.value)}
                  rows={5} placeholder="https://www.fca.org.uk/publication/...&#10;one URL per line"
                  className="w-full rounded-lg border border-border bg-surface p-3 text-sm text-ink placeholder:text-muted focus:outline-none focus:ring-2 focus:ring-accent/40" />
              ) : (
                <input ref={fileRef} type="file" accept=".pdf,.html,.htm"
                  className="block w-full text-sm text-ink-soft file:mr-3 file:rounded-lg file:border-0 file:bg-accent file:px-3 file:py-2 file:text-sm file:font-medium file:text-accent-fg" />
              )}

              <div>
                <label className="mb-1 block text-xs font-medium text-ink-soft">Month</label>
                <Input type="month" value={month} onChange={(e) => setMonth(e.target.value)}
                  className="w-44" />
              </div>

              {error ? <p className="text-xs text-danger">{error}</p> : null}
              {done ? <p className="text-xs text-ok">{done}</p> : null}
            </div>

            <div className="flex justify-end gap-2 border-t border-border px-5 py-3.5">
              <Button variant="outline" onClick={() => setOpen(false)} disabled={busy}>
                Close
              </Button>
              <Button onClick={submit} disabled={busy}>
                {busy ? "Adding…" : "Add & process"}
              </Button>
            </div>
          </div>
        </div>
      ) : null}
    </>
  );
}
