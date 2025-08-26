// web_version/frontend/app/layout.tsx
import "./globals.css";

export const metadata = {
  title: "Virtual Makeup — Live",
  description: "Virtual makeup demo (WebSocket → server-side MediaPipe)",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}