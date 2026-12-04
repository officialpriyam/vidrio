"use client";

import { Activity as ActivityIcon } from "lucide-react";
import { useFormatter } from "next-intl";
import { Button } from "@/components/ui/button";
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle, SheetTrigger } from "@/components/ui/sheet";
import { appendActivity, PROCESSING_LABELS, type Activity, type ActivityEntry } from "@/lib/processing-activity";

export function ProcessingActivitySheet({ current, history, progress, updatedAt }: {
  current: Activity;
  history: readonly ActivityEntry[];
  progress: number;
  updatedAt: number;
}) {
  const format = useFormatter();
  const entries = appendActivity(history, current, updatedAt);
  const percent = Number.isFinite(progress) ? Math.min(100, Math.max(0, Math.round(progress))) : 0;
  return (
    <Sheet>
      <SheetTrigger asChild>
        <Button size="sm" variant="outline"><ActivityIcon className="size-4" />Processing activity</Button>
      </SheetTrigger>
      <SheetContent side="right" className="safe-area-inset-bottom w-full sm:max-w-md">
        <SheetHeader>
          <SheetTitle>Processing activity</SheetTitle>
          <SheetDescription>Updates for this video since you opened the page.</SheetDescription>
        </SheetHeader>
        <div className="mx-4 rounded-xl border bg-muted/35 p-4">
          <div role="status" className="flex items-center justify-between gap-3 text-sm">
            <span>{PROCESSING_LABELS[current.stage]}</span>
            <span className="tabular-nums text-muted-foreground">{percent}%</span>
          </div>
          <progress className="mt-2 h-2 w-full accent-primary" aria-label="Video progress" max={100} value={percent} />
        </div>
        <ol aria-label="Recent processing steps" className="min-h-0 flex-1 overflow-y-auto px-4 pb-4">
          {[...entries].reverse().map((entry, index) => (
            <li key={`${entry.at}:${index}`} className="flex items-start justify-between gap-3 border-b py-3 text-sm">
              <span>{PROCESSING_LABELS[entry.stage]}{entry.current && entry.total ? ` · ${entry.current} of ${entry.total}` : ""}</span>
              {Number.isFinite(entry.at) && <time className="shrink-0 text-xs text-muted-foreground">{format.dateTime(entry.at, { timeStyle: "medium" })}</time>}
            </li>
          ))}
        </ol>
      </SheetContent>
    </Sheet>
  );
}
