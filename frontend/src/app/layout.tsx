import type { Metadata, Viewport } from "next";
import { Be_Vietnam_Pro, JetBrains_Mono } from "next/font/google";
import localFont from "next/font/local";
import type { ReactNode } from "react";
import { Shell } from "@/components/Shell";
import { BOOT } from "@/lib/preferences";
import "@/styles/tokens.css";
import "@/styles/base.css";
import "@/styles/ui.css";
import "@/styles/app.css";

// Drawn by Vietnamese designers for stacked marks (ế, ậ, ỡ). Next.js downloads it at build time and serves it itself.
const sans = Be_Vietnam_Pro({ subsets: ["vietnamese", "latin"], weight: ["400", "500", "600"], variable: "--font-sans" });
// What AMA says: headings, answers, steps. Marks stay clear when stacked (ẫ, ưỡ, uỷ); opsz thins the strokes at large sizes.
// Newsreader (OFL, licence beside the file) cut to Latin and Vietnamese, weights 400 to 500: 83 KB instead of 246.
// Not preloaded: on a slow line the page and its code come first, and the text shows in the fallback until then.
const serif = localFont({ src: "../fonts/newsreader-vi.woff2", weight: "400 500", preload: false, variable: "--font-serif" });
// Error codes and model numbers only: 0/O, 1/I and 5/S must not be mistaken for each other.
const mono = JetBrains_Mono({ subsets: ["latin"], weight: "500", variable: "--font-mono" });

export const metadata: Metadata = {
  // the title is set by each page (<PageTitle>), because it can be the name of a diagnosis
  description: "Chẩn đoán sự cố thiết bị gia dụng theo từng bước, có dẫn nguồn tài liệu",
};
export const viewport: Viewport = {
  viewportFit: "cover",
  interactiveWidget: "resizes-content", // the phone keyboard pushes the message box up instead of covering it
  themeColor: [
    { media: "(prefers-color-scheme: light)", color: "#fefefd" },
    { media: "(prefers-color-scheme: dark)", color: "#1b1d1b" },
  ],
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="vi" className={`${sans.variable} ${serif.variable} ${mono.variable}`} suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: BOOT }} />
      </head>
      <body>
        <Shell>{children}</Shell>
      </body>
    </html>
  );
}
