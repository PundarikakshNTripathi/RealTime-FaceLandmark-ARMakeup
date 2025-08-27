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

  // Expose utility methods for saving/exporting frames
  useImperativeHandle(ref, () => ({
    getOriginalBlob: () =>
      new Promise<Blob | null>((resolve) => {
        if (!canvasRef.current) return resolve(null);
        canvasRef.current.toBlob((blob) => resolve(blob), "image/jpeg", 0.9);
      }),
    getProcessedDataURL: () => outRef.current?.src ?? null,
  }));

  // Initialize webcam feed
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
          console.error("Error accessing camera", e);
        }
      } else {
        console.error("getUserMedia not supported in this environment.");
      }
    })();
    return () => {
      mounted = false;
      // Clean up video stream when component unmounts
      if (videoRef.current && videoRef.current.srcObject) {
        const s = videoRef.current.srcObject as MediaStream;
        s.getTracks().forEach((t) => t.stop());
      }
    };
  }, []);

  // WebSocket connection for sending/receiving frames
  useEffect(() => {
    const ws = new WebSocket(wsUrl);
    wsRef.current = ws;

    ws.onopen = () => {
      console.log("WebSocket connected");
      connectedRef.current = true;
    };

    ws.onclose = () => {
      console.log("WebSocket disconnected");
      connectedRef.current = false;
    };

    ws.onmessage = (ev) => {
      try {
        const data = JSON.parse(ev.data);
        if (data.type === "frame") {
          if (outRef.current) outRef.current.src = data.frame;
        }
      } catch (e) {
        console.warn("Failed to parse WebSocket message", e);
      }
    };

    return () => {
      ws.close();
    };
  }, [wsUrl]);

  // Continuously capture video frames and send them to the server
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

      // Resize canvas to match scaled frame
      canvasRef.current.width = w;
      canvasRef.current.height = h;

      const ctx = canvasRef.current.getContext("2d");
      if (!ctx) {
        raf = requestAnimationFrame(sendLoop);
        return;
      }

      // Draw current webcam frame to canvas
      ctx.drawImage(videoRef.current, 0, 0, w, h);

      const now = performance.now();
      if (now - lastSend > 100) {
        lastSend = now;

        // Encode and send frame with current settings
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
          // Ignore transient send errors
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