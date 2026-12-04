import { describe, expect, it } from "vitest";

import {
  AUTO_EDIT_OFF,
  AUTO_EDIT_UNAVAILABLE,
  autoEditCreateFields,
  parseAutoEditInfo,
  type AutoEditInfo,
} from "./auto-edit-request";

const INFO: AutoEditInfo = { enabled: true, tracks: [{ id: "lofi", label: "Lofi" }] };

describe("parseAutoEditInfo", () => {
  it("is not offered for junk or any non-true enabled", () => {
    expect(parseAutoEditInfo(null)).toEqual(AUTO_EDIT_UNAVAILABLE);
    expect(parseAutoEditInfo({ enabled: "true" })).toEqual(AUTO_EDIT_UNAVAILABLE);
    expect(parseAutoEditInfo({ enabled: false, tracks: [{ id: "lofi", label: "Lofi" }] }).enabled).toBe(false);
  });

  it("keeps only well-formed tracks and falls back to the id for a missing label", () => {
    const info = parseAutoEditInfo({
      enabled: true,
      tracks: [{ id: "lofi", label: "Lofi" }, { id: "bad id" }, { label: "No id" }, "nope", { id: "night", label: " " }],
    });
    expect(info).toEqual({ enabled: true, tracks: [{ id: "lofi", label: "Lofi" }, { id: "night", label: "night" }] });
  });
});

describe("autoEditCreateFields", () => {
  it("sends nothing when the deployment does not offer it", () => {
    expect(autoEditCreateFields(null, { music: true, track: "lofi" })).toEqual({});
    expect(autoEditCreateFields(AUTO_EDIT_UNAVAILABLE, { music: true, track: "lofi" })).toEqual({});
  });

  it("sends nothing while music is off", () => {
    expect(autoEditCreateFields(INFO, AUTO_EDIT_OFF)).toEqual({});
  });

  it("sends the chosen track, falling back to auto for anything malformed", () => {
    expect(autoEditCreateFields(INFO, { music: true, track: "lofi" })).toEqual({
      auto_edit: { music: true, music_track: "lofi" },
    });
    expect(autoEditCreateFields(INFO, { music: true, track: "not a track" })).toEqual({
      auto_edit: { music: true, music_track: "auto" },
    });
  });

  it("allows effects and montage without turning music on", () => {
    expect(autoEditCreateFields(INFO, {
      ...AUTO_EDIT_OFF, effects: "medium", whenNeeded: true, montage: true, montageCount: 4,
    })).toEqual({ auto_edit: { effects: "medium", when_needed: true, montage: true, montage_count: 4 } });
  });
});
