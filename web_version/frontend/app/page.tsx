// web_version/frontend/app/page.tsx
"use client";
import React, { useRef, useState } from "react";
import dynamic from "next/dynamic";
import Controls from "./components/controls";

// dynamic import to avoid SSR issues
const WebcamCanvas = dynamic(() => import("./components/WebcamCanvas"), { ssr: false });

export default function Page() {
  const webcamRef = useRef<any>(null);
  // Access NEXT_PUBLIC_ env variables safely in client components
  const defaultWs = process.env.NEXT_PUBLIC_BACKEND_WS || "ws://localhost:8000/ws";
  const [wsUrl, setWsUrl] = useState<string>(defaultWs);

  const [settings, setSettings] = useState({
    style_idx: 0,
    lip: true,
    eye: true,
    brow: true,
    blush: true,
    forehead: true,
    max_width: 480,
  });

  async function handleSnapshot() {
    // call child to get original blob for upload
    if (!webcamRef.current) return alert("Camera not ready");
    const blob: Blob | null = await webcamRef.current.getOriginalBlob();
    if (!blob) return alert("No image captured");
    const fd = new FormData();
    fd.append("image", blob, "snapshot.jpg");
    try {
      const res = await fetch("http://localhost:8000/snapshot", {
        method: "POST",
        body: fd,
      });
      if (!res.ok) throw new Error("Snapshot failed");
      const blobOut = await res.blob();
      const url = URL.createObjectURL(blobOut);
      // open in new tab
      window.open(url, "_blank");
    } catch (e: any) {
      alert("Snapshot error: " + (e?.message ?? e));
    }
  }

  return (
    <main className="min-h-screen flex items-center justify-center p-6">
      <div className="max-w-6xl w-full bg-white rounded-2xl shadow-lg p-6 grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="md:col-span-2">
          <h2 className="text-xl font-semibold mb-2">Virtual Makeup — Live</h2>
          <p className="text-sm text-gray-500 mb-4">WebSocket → server-side MediaPipe processing.</p>
          <WebcamCanvas ref={webcamRef} wsUrl={wsUrl} settings={settings} />
          <div className="mt-3 flex gap-3">
            <button className="px-3 py-2 bg-indigo-600 text-white rounded" onClick={handleSnapshot}>
              Snapshot (save processed)
            </button>
            <button className="px-3 py-2 border rounded" onClick={() => setWsUrl(defaultWs)}>
              Reset WS
            </button>
          </div>
        </div>

        <div>
          <Controls settings={settings} setSettings={setSettings} />
          <div className="text-xs text-gray-500 mt-4">
            Tip: reduce <b>max width</b> to lower CPU load on slow machines.
          </div>
        </div>
      </div>
    </main>
  );
}
