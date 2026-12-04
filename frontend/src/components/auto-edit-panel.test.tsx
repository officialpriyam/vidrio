import { fireEvent, render, renderHook, screen, waitFor } from "@testing-library/react";
import { useState } from "react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { AUTO_EDIT_OFF, AUTO_EDIT_UNAVAILABLE, type AutoEditInfo, type AutoEditState } from "@/lib/auto-edit-request";
import { AutoEditPanel, useAutoEditInfo } from "./auto-edit-panel";

const INFO: AutoEditInfo = {
  enabled: true,
  tracks: [{ id: "lofi", label: "Lofi" }, { id: "night", label: "Night Drive" }],
};

function Harness({ info = INFO, onChange }: { info?: AutoEditInfo; onChange?: (state: AutoEditState) => void }) {
  const [value, setValue] = useState<AutoEditState>(AUTO_EDIT_OFF);
  return <AutoEditPanel value={value} info={info} onChange={(next) => { setValue(next); onChange?.(next); }} />;
}

afterEach(() => { vi.unstubAllGlobals(); });

describe("AutoEditPanel", () => {
  it("is visibly beta, explains it, and starts with music off", () => {
    render(<Harness />);
    expect(screen.getByText("Beta")).toBeInTheDocument();
    expect(screen.getByText(/results may vary/)).toBeInTheDocument();
    expect(screen.getByRole("switch", { name: "Background music" })).not.toBeChecked();
    // Nothing else to set while it is off.
    expect(screen.queryByRole("combobox", { name: "Track" })).not.toBeInTheDocument();
    expect(screen.getByText(/royalty-free or licensed/)).toBeInTheDocument();
  });

  it("offers auto or a specific library track once music is on", () => {
    const onChange = vi.fn();
    render(<Harness onChange={onChange} />);

    fireEvent.click(screen.getByRole("switch", { name: "Background music" }));

    expect(onChange).toHaveBeenLastCalledWith({ music: true, track: "auto" });
    expect(screen.getByRole("combobox", { name: "Track" })).toHaveTextContent("Match the video");
    expect(screen.getByLabelText("Upload a track")).toBeInTheDocument();
  });

  it("uploads a file and selects the stored track", async () => {
    const onChange = vi.fn();
    const fetchMock = vi.fn(async (_input: RequestInfo | URL, init?: RequestInit) => {
      if (init?.method === "POST") return Response.json({ track: { id: "new-track", label: "New track" } });
      return Response.json(INFO);
    });
    vi.stubGlobal("fetch", fetchMock);
    render(<Harness onChange={onChange} />);
    fireEvent.click(screen.getByRole("switch", { name: "Background music" }));

    const file = new File(["abc"], "new-track.mp3", { type: "audio/mpeg" });
    fireEvent.change(screen.getByLabelText("Upload a track"), { target: { files: [file] } });

    await waitFor(() => expect(onChange).toHaveBeenLastCalledWith({ music: true, track: "new-track" }));
    const post = fetchMock.mock.calls.find(([, init]) => init?.method === "POST");
    expect(post?.[0]).toBe("/api/auto-edit/tracks");
    expect((post?.[1]?.body as FormData).get("file")).toBe(file);
  });

  it("says when an upload was refused", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => Response.json({ detail: "no" }, { status: 422 })));
    render(<Harness />);
    fireEvent.click(screen.getByRole("switch", { name: "Background music" }));

    fireEvent.change(screen.getByLabelText("Upload a track"), {
      target: { files: [new File(["x"], "clip.mp4", { type: "video/mp4" })] },
    });

    expect(await screen.findByRole("alert")).toHaveTextContent(/couldn't be uploaded/);
  });
});

describe("useAutoEditInfo", () => {
  it("reads the switch and the track list", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => Response.json({ enabled: true, tracks: [{ id: "lofi", label: "Lofi" }] })));
    const { result } = renderHook(() => useAutoEditInfo(true));
    expect(result.current).toBeNull();
    await waitFor(() => expect(result.current?.enabled).toBe(true));
    expect(result.current?.tracks).toEqual([{ id: "lofi", label: "Lofi" }]);
    expect(fetch).toHaveBeenCalledWith("/api/auto-edit", { cache: "no-store" });
  });

  it("stays quiet when signed out", () => {
    vi.stubGlobal("fetch", vi.fn());
    const { result } = renderHook(() => useAutoEditInfo(false));
    expect(result.current).toBeNull();
    expect(fetch).not.toHaveBeenCalled();
  });

  it("treats an older backend's 404 as not offered", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => new Response("Not found", { status: 404 })));
    const { result } = renderHook(() => useAutoEditInfo(true));
    await waitFor(() => expect(result.current).toEqual(AUTO_EDIT_UNAVAILABLE));
  });
});
