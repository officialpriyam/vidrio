import { describe, expect, it } from "vitest";
import { appendActivity, processingActivity } from "./processing-activity";

describe("processing activity", () => {
  it("returns fixed stages and a bounded clip counter", () => {
    expect(processingActivity("processing", 74, "Auto Edit: adding music to clip 1/3..."))
      .toEqual({ stage: "autoEdit", current: 1, total: 3 });
    expect(processingActivity("processing", 74, "Rendering clip 7/2"))
      .toEqual({ stage: "render" });
  });

  it("never includes raw errors, topic text, URLs or other worker data", () => {
    expect(processingActivity("error", 30, "Traceback: token=secret; https://private.example"))
      .toEqual({ stage: "failed" });
    expect(processingActivity("processing", 50, "Finding where 'private topic' comes up..."))
      .toEqual({ stage: "find" });
  });

  it("deduplicates a repeated event and retains at most thirty steps", () => {
    let entries = appendActivity([], { stage: "queued" }, 1);
    expect(appendActivity(entries, { stage: "queued" }, 2)).toBe(entries);
    for (let index = 1; index <= 35; index++) {
      entries = appendActivity(entries, { stage: "render", current: index, total: 35 }, index);
    }
    expect(entries).toHaveLength(30);
    expect(entries[29].current).toBe(35);
  });
});
