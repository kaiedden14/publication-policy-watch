"use client";

import {
  FileText,
  LayoutDashboard,
  Library,
  Radio,
  GanttChartSquare,
} from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { cn } from "@/lib/utils";

const NAV = [
  { href: "/", label: "Dashboard", icon: LayoutDashboard, exact: true },
  { href: "/library", label: "Document library", icon: Library },
  { href: "/timeline", label: "Regulatory timeline", icon: GanttChartSquare },
  { href: "/reports", label: "Quarterly reports", icon: FileText },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();

  return (
    <div className="flex min-h-screen">
      <aside className="hidden w-64 shrink-0 flex-col border-r border-border bg-surface md:flex">
        <div className="flex items-center gap-2.5 px-5 py-5">
          <span className="flex size-8 items-center justify-center rounded-lg bg-accent text-accent-fg">
            <Radio className="size-4" />
          </span>
          <div className="leading-tight">
            <p className="text-sm font-semibold text-ink">Policy Watch</p>
            <p className="text-xs text-muted">FinTech West</p>
          </div>
        </div>
        <nav className="flex flex-1 flex-col gap-1 px-3 py-2">
          {NAV.map((item) => {
            const active = item.exact
              ? pathname === item.href
              : pathname.startsWith(item.href);
            const Icon = item.icon;
            return (
              <Link
                key={item.href}
                href={item.href}
                className={cn(
                  "flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors",
                  active
                    ? "bg-accent-soft text-accent"
                    : "text-ink-soft hover:bg-bg",
                )}
              >
                <Icon className="size-4" />
                {item.label}
              </Link>
            );
          })}
        </nav>
        <div className="px-5 py-4 text-xs text-muted">
          Regulatory intelligence
        </div>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex h-14 items-center justify-between border-b border-border bg-surface/80 px-6 backdrop-blur">
          <div className="md:hidden flex items-center gap-2 font-semibold text-ink">
            <Radio className="size-4 text-accent" /> Policy Watch
          </div>
          <div className="ml-auto text-xs text-muted">
            UK financial regulation &middot; FinTech intelligence
          </div>
        </header>
        <main className="flex-1 px-6 py-6 lg:px-8">
          <div className="mx-auto w-full max-w-6xl">{children}</div>
        </main>
      </div>
    </div>
  );
}
