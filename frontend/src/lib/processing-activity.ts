export const PROCESSING_LABELS = {
  queued: "Waiting for a worker",
  fetch: "Preparing the source video",
  transcribe: "Transcribing the audio",
  find: "Finding clip-worthy moments",
  sections: "Preparing the selected video sections",
  render: "Rendering clips",
  autoEdit: "Applying Auto Edit",
  montage: "Building the montage",
  complete: "Clips are ready",
  failed: "Processing stopped before completion",
  cancelled: "Processing was cancelled",
  processing: "Processing the video",
} as const;

type Stage = keyof typeof PROCESSING_LABELS;
export type Activity = { stage: Stage; current?: number; total?: number };
export type ActivityEntry = Activity & { at: number };

export function processingActivity(status: string, progress: number, message: string): Activity {
  if (status === "completed") return { stage: "complete" };
  if (status === "failed" || status === "error") return { stage: "failed" };
  if (status === "cancelled") return { stage: "cancelled" };
  if (status === "queued" || status === "pending") return { stage: "queued" };
  // Match only the worker's stage prefixes. Never use its message as display text.
  const value = typeof message === "string" ? message.trim() : "";
  if (/^Auto Edit: building montage/i.test(value)) return { stage: "montage" };
  const editing = /^Auto Edit: (?:adding music|applying edits)\b/i.test(value);
  const rendering = /^(?:Creating|Rendering) (?:clip|part|recap|trailer)\b/i.test(value);
  if (editing || rendering) {
    const stage = editing ? "autoEdit" : "render";
    const match = /(?:clip|part|recap|trailer) ([1-9]\d{0,2})\/([1-9]\d{0,2})(?:\.{3})?$/i.exec(value);
    if (match && Number(match[1]) <= Number(match[2])) {
      return { stage, current: Number(match[1]), total: Number(match[2]) };
    }
    return { stage };
  }
  if (/^Downloading selected segments/i.test(value)) return { stage: "sections" };
  if (/^(?:Transcribing|Generating transcript)\b/i.test(value)) return { stage: "transcribe" };
  if (/^(?:Reading|Mapping|Planning|Picking|Choosing|Writing|Checking|Finding|Analyzing)\b/i.test(value)) return { stage: "find" };
  if (/^(?:Preparing|Fetching|Downloading|Loading|Extracting)\b/i.test(value)) return { stage: "fetch" };
  if (progress >= 70) return { stage: "render" };
  if (progress >= 45) return { stage: "find" };
  if (progress >= 30) return { stage: "transcribe" };
  return { stage: "processing" };
}

export function activityKey({ stage, current, total }: Activity) {
  return `${stage}:${current ?? ""}:${total ?? ""}`;
}

export function appendActivity(entries: readonly ActivityEntry[], activity: Activity, at: number) {
  if (entries.length && activityKey(entries[entries.length - 1]) === activityKey(activity)) return entries;
  return [...entries.slice(-29), { ...activity, at }];
}
