// web_version/frontend/app/components/WebcamCanvas.tsx
"use client";
import React, {
  forwardRef,
  useEffect,
  useRef,
  useImperativeHandle,
} from "react";

type Settings = {
  style_idx: number;
  lip: boolean;
  eye: boolean;
  brow: boolean;
  blush: boolean;
  forehead: boolean;
  max_width: number;
};

type Props = {
  wsUrl: string;
  settings: Settings;
};

const WebcamCanvas = forwardRef((props: Props, ref) => {
  const { wsUrl, settings } = props;
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const outRef = useRef<HTMLImageElement | null>(null);
  const wsRef = useRef<WebSocket | null>(null);
  const connectedRef = useRef(false);

  useImperativeHandle(ref, () => ({
    getOriginalBlob: () =>
      new Promise<Blob | null>((resolve) => {
        if (!canvasRef.current) return resolve(null);
        canvasRef.current.toBlob((blob) => resolve(blob), "image/jpeg", 0.9);
      }),
    getProcessedDataURL: () => outRef.current?.src ?? null,
  }));

  useEffect(() => {
    let mounted = true;
    (async () => {
      if (
        typeof navigator !== "undefined" &&
        navigator.mediaDevices &&
        typeof navigator.mediaDevices.getUserMedia === "function"
      ) {
        try {
          const stream = await navigator.mediaDevices.getUserMedia({
            video: { width: 640, height: 480 },
            audio: false,
          });
          if (mounted && videoRef.current) {
            videoRef.current.srcObject = stream;
            await videoRef.current.play();
          }
        } catch (e) {
          console.error("camera error", e);
        }
      } else {
        console.error("getUserMedia is not available in this environment.");
      }
    })();
    return () => {
      mounted = false;
      if (videoRef.current && videoRef.current.srcObject) {
        const s = videoRef.current.srcObject as MediaStream;
        s.getTracks().forEach((t) => t.stop());
      }
    };
  }, []);

  useEffect(() => {
    const ws = new WebSocket(wsUrl);
    wsRef.current = ws;
    ws.onopen = () => {
      console.log("WS open");
      connectedRef.current = true;
    };
    ws.onclose = () => {
      console.log("WS closed");
      connectedRef.current = false;
    };
    ws.onmessage = (ev) => {
      try {
        const data = JSON.parse(ev.data);
        if (data.type === "frame") {
          if (outRef.current) outRef.current.src = data.frame;
        }
      } catch (e) {
        console.warn("ws msg parse", e);
      }
    };
    return () => {
      ws.close();
    };
  }, [wsUrl]);

  useEffect(() => {
    let raf = 0;
    let lastSend = 0;
    const sendLoop = () => {
      if (!videoRef.current || !canvasRef.current) {
        raf = requestAnimationFrame(sendLoop);
        return;
      }
      const vw = videoRef.current.videoWidth || 640;
      const vh = videoRef.current.videoHeight || 480;
      const targetW = settings.max_width;
      const scale = Math.min(1, targetW / vw);
      const w = Math.max(1, Math.floor(vw * scale));
      const h = Math.max(1, Math.floor(vh * scale));
      canvasRef.current.width = w;
      canvasRef.current.height = h;
      const ctx = canvasRef.current.getContext("2d");
      if (!ctx) {
        raf = requestAnimationFrame(sendLoop);
        return;
      }
      ctx.drawImage(videoRef.current, 0, 0, w, h);
      const now = performance.now();
      if (now - lastSend > 100) {
        lastSend = now;
        // send as dataURL
        const dataUrl = canvasRef.current.toDataURL("image/jpeg", 0.75);
        const payload = {
          type: "frame",
          frame: dataUrl,
          settings,
        };
        try {
          if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
            wsRef.current.send(JSON.stringify(payload));
          }
        } catch (e) {
          // ignore send errors
        }
      }
      raf = requestAnimationFrame(sendLoop);
    };
    raf = requestAnimationFrame(sendLoop);
    return () => cancelAnimationFrame(raf);
  }, [settings]);

  return (
    <div className="relative bg-gray-100 rounded-lg overflow-hidden">
      <video ref={videoRef} className="hidden" playsInline />
      <canvas ref={canvasRef} className="w-full" />
      <img ref={outRef} alt="Processed" className="w-full block" />
      <div className="absolute top-2 left-2 bg-black/40 text-white px-2 py-1 rounded text-xs">
        {connectedRef.current ? "Connected" : "Disconnected"}
      </div>
    </div>
  );
});

export default WebcamCanvas;