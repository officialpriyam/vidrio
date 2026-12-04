// Auto Edit (beta) on the request side: what `/api/auto-edit` offers and what a create body may carry.
// Pure (no DOM, no React). Unless the backend says `enabled === true` (flag off, an old backend's 404, a failed
// fetch), a create body carries no `auto_edit`, so an existing deployment behaves exactly as before.
export interface AutoEditTrack {
  id: string;
  label: string;
}

export interface AutoEditInfo {
  /** `AUTO_EDIT_BETA` on the deployment. Nothing about Auto Edit shows unless this is exactly true. */
  enabled: boolean;
  tracks: readonly AutoEditTrack[];
}

export interface AutoEditState {
  music: boolean;
  /** `"auto"` picks a track server-side; otherwise a track id from `info.tracks`. */
  track: string;
  effects?: "off" | "low" | "medium" | "high";
  whenNeeded?: boolean;
  montage?: boolean;
  montageCount?: number;
}

type AutoEditPayload = {
  music?: true;
  music_track?: string;
  effects?: "low" | "medium" | "high";
  when_needed?: true;
  montage?: true;
  montage_count?: number;
};

export const AUTO_EDIT_OFF: AutoEditState = { music: false, track: "auto" };
export const AUTO_EDIT_UNAVAILABLE: AutoEditInfo = { enabled: false, tracks: [] };

const TRACK_ID = /^[A-Za-z0-9_-]{1,96}$/;

function asTrack(raw: unknown): AutoEditTrack | null {
  if (!raw || typeof raw !== "object") return null;
  const value = raw as Record<string, unknown>;
  if (typeof value.id !== "string" || !TRACK_ID.test(value.id)) return null;
  const label = typeof value.label === "string" ? value.label.trim() : "";
  return { id: value.id, label: label || value.id };
}

/** `GET /api/auto-edit`: anything malformed means "not offered", never a broken panel. */
export function parseAutoEditInfo(raw: unknown): AutoEditInfo {
  if (!raw || typeof raw !== "object") return AUTO_EDIT_UNAVAILABLE;
  const value = raw as Record<string, unknown>;
  const tracks = Array.isArray(value.tracks)
    ? value.tracks.map(asTrack).filter((track): track is AutoEditTrack => track !== null)
    : [];
  return { enabled: value.enabled === true, tracks };
}

/** Only send settings for the enabled capabilities. */
export function autoEditCreateFields(
  info: AutoEditInfo | null | undefined,
  state: AutoEditState,
): { auto_edit?: AutoEditPayload } {
  if (!info?.enabled) return {};
  const effects = state.effects && state.effects !== "off" ? state.effects : undefined;
  if (!state.music && !effects && !state.montage) return {};
  const fields: AutoEditPayload = {};
  if (state.music) {
    fields.music = true;
    fields.music_track = TRACK_ID.test(state.track) ? state.track : "auto";
  }
  if (effects) fields.effects = effects;
  if (state.montage) {
    fields.montage = true;
    fields.montage_count = Math.max(2, Math.min(4, Math.round(state.montageCount ?? 3)));
  }
  if (state.whenNeeded && (state.music || effects)) fields.when_needed = true;
  return { auto_edit: fields };
}
