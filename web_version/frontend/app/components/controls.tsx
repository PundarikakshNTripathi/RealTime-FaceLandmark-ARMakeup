"use client";
import React from "react";

type Settings = {
  style_idx: number;
  lip: boolean;
  eye: boolean;
  brow: boolean;
  blush: boolean;
  forehead: boolean;
  max_width: number;
};

export default function Controls({
  settings,
  setSettings,
}: {
  settings: Settings;
  setSettings: (s: Settings) => void;
}) {
  // Helper to toggle individual makeup features on/off
  const toggle = (k: keyof Settings) => {
    setSettings({ ...settings, [k]: !(settings as any)[k] } as Settings);
  };

  return (
    <div className="space-y-4">
      {/* Preset styles */}
      <div className="p-4 border rounded">
        <div className="font-medium mb-2">Presets</div>
        <div className="flex gap-2">
          <button
            className={`px-3 py-1 rounded ${
              settings.style_idx === 0 ? "bg-indigo-600 text-white" : "border"
            }`}
            onClick={() => setSettings({ ...settings, style_idx: 0 })}
          >
            Natural
          </button>
          <button
            className={`px-3 py-1 rounded ${
              settings.style_idx === 1 ? "bg-pink-600 text-white" : "border"
            }`}
            onClick={() => setSettings({ ...settings, style_idx: 1 })}
          >
            Glam
          </button>
          <button
            className={`px-3 py-1 rounded ${
              settings.style_idx === 2 ? "bg-rose-600 text-white" : "border"
            }`}
            onClick={() => setSettings({ ...settings, style_idx: 2 })}
          >
            Party
          </button>
        </div>
      </div>

      {/* Individual feature toggles */}
      <div className="p-4 border rounded">
        <div className="font-medium mb-2">Features</div>
        <div className="grid grid-cols-2 gap-2">
          <button
            className={`py-1 px-2 rounded ${
              settings.lip ? "bg-indigo-500 text-white" : "border"
            }`}
            onClick={() => toggle("lip")}
          >
            Lips
          </button>
          <button
            className={`py-1 px-2 rounded ${
              settings.eye ? "bg-indigo-500 text-white" : "border"
            }`}
            onClick={() => toggle("eye")}
          >
            Eyeshadow
          </button>
          <button
            className={`py-1 px-2 rounded ${
              settings.brow ? "bg-indigo-500 text-white" : "border"
            }`}
            onClick={() => toggle("brow")}
          >
            Brows
          </button>
          <button
            className={`py-1 px-2 rounded ${
              settings.blush ? "bg-indigo-500 text-white" : "border"
            }`}
            onClick={() => toggle("blush")}
          >
            Blush
          </button>
          <button
            className={`py-1 px-2 rounded ${
              settings.forehead ? "bg-indigo-500 text-white" : "border"
            }`}
            onClick={() => toggle("forehead")}
          >
            Forehead
          </button>
          <button
            className="py-1 px-2 rounded border"
            onClick={() =>
              setSettings({
                ...settings,
                lip: true,
                eye: true,
                brow: true,
                blush: true,
                forehead: true,
              })
            }
          >
            All On
          </button>
        </div>
      </div>

      {/* Image resolution/performance control */}
      <div className="p-4 border rounded">
        <div className="font-medium mb-2">Performance</div>
        <div className="text-sm text-gray-600 mb-2">
          Max width (pixels sent to server)
        </div>
        <input
          type="range"
          min={160}
          max={800}
          value={settings.max_width}
          onChange={(e) =>
            setSettings({ ...settings, max_width: Number(e.target.value) })
          }
        />
        <div className="text-xs mt-1">{settings.max_width}px</div>
      </div>
    </div>
  );
}