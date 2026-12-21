import type { Metadata, Viewport } from "next";
import { Be_Vietnam_Pro } from "next/font/google";
import type { ReactNode } from "react";
import { Shell } from "@/components/Shell";
import "./globals.css";

// Drawn by Vietnamese designers for stacked marks (ế, ậ, ỡ). Next.js downloads it at build time and serves it itself.
const font = Be_Vietnam_Pro({ subsets: ["vietnamese", "latin"], weight: ["400", "500", "600"], variable: "--font" });

export const metadata: Metadata = {
  title: "Trợ lý sửa chữa thiết bị",
  description: "Chẩn đoán sự cố thiết bị gia dụng có dẫn nguồn tài liệu",
};
export const viewport: Viewport = { themeColor: "#ffffff" };

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="vi" className={font.variable}>
      <body>
        <Shell>{children}</Shell>
      </body>
    </html>
  );
}
