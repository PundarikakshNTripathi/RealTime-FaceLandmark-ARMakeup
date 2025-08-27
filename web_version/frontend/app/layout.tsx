import React from "react";
import "./globals.css";

/**
 * Metadata for the application.
 */
export const metadata = {
  title: "Virtual Makeup — Live",
  description: "Real-time virtual makeup demo using WebSocket + MediaPipe",
};

/**
 * Root layout for the Next.js app.
 */
export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}