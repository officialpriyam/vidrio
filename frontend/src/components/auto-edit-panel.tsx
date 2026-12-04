"use client";

// The create screen's "Auto Edit (Beta)" settings. Shown only when `/api/auto-edit` says the deployment runs the
// beta; every capability starts off. Music mixes at low volume and ducks under speech on the worker.
import { useRef, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useTranslations } from "next-intl";
import { Upload } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Switch } from "@/components/ui/switch";
import {
  AUTO_EDIT_UNAVAILABLE,
  parseAutoEditInfo,
  type AutoEditInfo,
  type AutoEditState,
} from "@/lib/auto-edit-request";

export const autoEditInfoKey = ["auto-edit-info"] as const;

/** A network error or a 5xx throws so a refresh keeps what is known; any other non-OK answer means "not offered". */
async function loadAutoEditInfo(): Promise<AutoEditInfo> {
  const response = await fetch("/api/auto-edit", { cache: "no-store" });
  if (response.status >= 500) throw new Error(`Failed to fetch Auto Edit: ${response.status}`);
  return response.ok ? parseAutoEditInfo(await response.json()) : AUTO_EDIT_UNAVAILABLE;
}

/** `GET /api/auto-edit` on mount; null until it answers, "not offered" when it cannot be read. */
export function useAutoEditInfo(active = true): AutoEditInfo | null {
  const { data, isError } = useQuery({
    queryKey: autoEditInfoKey,
    queryFn: loadAutoEditInfo,
    enabled: active,
    staleTime: 5_000,
    retry: false,
  });
  if (!active) return null;
  return data ?? (isError ? AUTO_EDIT_UNAVAILABLE : null);
}

export function AutoEditPanel({ value, onChange, info, disabled }: {
  value: AutoEditState;
  onChange: (state: AutoEditState) => void;
  info: AutoEditInfo;
  disabled?: boolean;
}) {
  const t = useTranslations("home");
  const queryClient = useQueryClient();
  const fileInput = useRef<HTMLInputElement>(null);
  const [uploading, setUploading] = useState(false);
  const [uploadFailed, setUploadFailed] = useState(false);
  const tracks = info.tracks;
  const effects = value.effects ?? "off";

  const upload = async (file: File) => {
    setUploading(true);
    setUploadFailed(false);
    try {
      const body = new FormData();
      body.append("file", file);
      const response = await fetch("/api/auto-edit/tracks", { method: "POST", body });
      if (!response.ok) throw new Error(`Upload failed: ${response.status}`);
      const payload = (await response.json()) as { track?: { id?: unknown } };
      await queryClient.invalidateQueries({ queryKey: autoEditInfoKey });
      const id = typeof payload.track?.id === "string" ? payload.track.id : null;
      if (id) onChange({ ...value, track: id });
    } catch {
      setUploadFailed(true);
    } finally {
      setUploading(false);
      if (fileInput.current) fileInput.current.value = "";
    }
  };

  return (
    <div className="space-y-3">
      <div className="flex items-start justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <p className="text-sm font-medium">{t("autoEdit.title")}</p>
            <Badge variant="secondary">{t("autoEdit.beta")}</Badge>
          </div>
          <p className="text-xs text-muted-foreground">{t("autoEdit.warning")}</p>
        </div>
      </div>

      <div className="flex items-center justify-between gap-4 border-t pt-3">
        <div className="min-w-0">
          <label htmlFor="auto-edit-music" className="text-sm font-medium">{t("autoEdit.music.label")}</label>
          <p className="text-xs text-muted-foreground">{t("autoEdit.music.hint")}</p>
        </div>
        <Switch
          id="auto-edit-music"
          checked={value.music}
          onCheckedChange={(music) => onChange({ ...value, music })}
          disabled={disabled}
        />
      </div>

      {value.music && (
        <div className="space-y-2">
          <Select value={value.track} onValueChange={(track) => onChange({ ...value, track })} disabled={disabled}>
            <SelectTrigger size="sm" className="w-full" aria-label={t("autoEdit.track")}><SelectValue /></SelectTrigger>
            <SelectContent>
              <SelectItem value="auto">{t("autoEdit.autoTrack")}</SelectItem>
              {tracks.map((track) => (
                <SelectItem key={track.id} value={track.id}>{track.label}</SelectItem>
              ))}
            </SelectContent>
          </Select>
          {tracks.length === 0 && <p className="text-xs text-muted-foreground">{t("autoEdit.noTracks")}</p>}
          <div className="flex items-center gap-2">
            <input
              ref={fileInput}
              type="file"
              accept=".m4a,.mp3,.wav,.ogg,.flac,.aac,audio/*"
              className="sr-only"
              aria-label={t("autoEdit.upload")}
              disabled={disabled || uploading}
              onChange={(event) => { const file = event.target.files?.[0]; if (file) void upload(file); }}
            />
            <button
              type="button"
              className="inline-flex items-center gap-1.5 text-xs font-medium text-muted-foreground underline-offset-2 hover:text-foreground hover:underline disabled:opacity-50"
              disabled={disabled || uploading}
              onClick={() => fileInput.current?.click()}
            >
              <Upload className="size-3.5" />
              {uploading ? t("autoEdit.uploading") : t("autoEdit.upload")}
            </button>
          </div>
          {uploadFailed && <p role="alert" className="text-xs text-destructive">{t("autoEdit.uploadFailed")}</p>}
        </div>
      )}

      <div className="flex items-center justify-between gap-4 border-t pt-3">
        <label htmlFor="auto-edit-effects" className="text-sm font-medium">Visual effects</label>
        <Switch id="auto-edit-effects" checked={effects !== "off"} disabled={disabled}
          onCheckedChange={(enabled) => onChange({ ...value, effects: enabled ? "low" : "off" })} />
      </div>
      {effects !== "off" && (
        <Select value={effects} disabled={disabled}
          onValueChange={(intensity: "low" | "medium" | "high") => onChange({ ...value, effects: intensity })}>
          <SelectTrigger size="sm" className="w-full" aria-label="Effects intensity"><SelectValue /></SelectTrigger>
          <SelectContent>
            <SelectItem value="low">Low</SelectItem>
            <SelectItem value="medium">Medium</SelectItem>
            <SelectItem value="high">High</SelectItem>
          </SelectContent>
        </Select>
      )}
      <div className="flex items-center justify-between gap-4 border-t pt-3">
        <label htmlFor="auto-edit-montage" className="text-sm font-medium">Build a montage</label>
        <Switch id="auto-edit-montage" checked={Boolean(value.montage)} disabled={disabled}
          onCheckedChange={(montage) => onChange({ ...value, montage })} />
      </div>
      {value.montage && (
        <Select value={String(value.montageCount ?? 3)} disabled={disabled}
          onValueChange={(count) => onChange({ ...value, montageCount: Number(count) })}>
          <SelectTrigger size="sm" className="w-full" aria-label="Montage clip count"><SelectValue /></SelectTrigger>
          <SelectContent>
            <SelectItem value="2">First 2 clips</SelectItem>
            <SelectItem value="3">First 3 clips</SelectItem>
            <SelectItem value="4">First 4 clips</SelectItem>
          </SelectContent>
        </Select>
      )}
      {(value.music || effects !== "off") && (
        <div className="flex items-center justify-between gap-4 border-t pt-3">
          <div>
            <label htmlFor="auto-edit-when-needed" className="text-sm font-medium">Only when needed</label>
            <p className="text-xs text-muted-foreground">Use audio pauses and transcript emphasis to decide where to edit.</p>
          </div>
          <Switch id="auto-edit-when-needed" checked={Boolean(value.whenNeeded)} disabled={disabled}
            onCheckedChange={(whenNeeded) => onChange({ ...value, whenNeeded })} />
        </div>
      )}

      <p className="text-[11px] leading-5 text-muted-foreground">{t("autoEdit.legal")}</p>
    </div>
  );
}
