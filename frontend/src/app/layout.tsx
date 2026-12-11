import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";
import { Providers } from "./providers";
import { Toaster } from "react-hot-toast";

const inter = Inter({ subsets: ["latin"], variable: "--font-inter" });

export const metadata: Metadata = {
  title: "NextStep - Job Discovery for Students",
  description: "Find your perfect job match with AI-powered job discovery and personalized alerts.",
  keywords: ["jobs", "career", "students", "internships", "job search", "AI matching"],
  authors: [{ name: "NextStep" }],
  creator: "NextStep",
  publisher: "NextStep",
  robots: "index, follow",
  openGraph: {
    type: "website",
    locale: "en_US",
    url: "https://app.nextstep.example.com",
    siteName: "NextStep",
    title: "NextStep - Job Discovery for Students",
    description: "Find your perfect job match with AI-powered job discovery and personalized alerts.",
    images: [
      {
        url: "/og-image.png",
        width: 1200,
        height: 630,
        alt: "NextStep",
      },
    ],
  },
  twitter: {
    card: "summary_large_image",
    title: "NextStep - Job Discovery for Students",
    description: "Find your perfect job match with AI-powered job discovery and personalized alerts.",
    images: ["/og-image.png"],
  },
  verification: {
    google: "google-site-verification-code",
  },
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className={`${inter.variable} antialiased`}>
      <head>
        <link rel="icon" href="/favicon.ico" sizes="any" />
        <link rel="icon" href="/icon.svg" type="image/svg+xml" />
        <link rel="apple-touch-icon" href="/apple-touch-icon.png" />
        <link rel="manifest" href="/manifest.json" />
      </head>
      <body className="min-h-screen bg-gray-50 dark:bg-gray-900">
        <Providers>
          {children}
          <Toaster
            position="bottom-right"
            toastOptions={{
              duration: 4000,
              style: {
                background: "#363636",
                color: "#fff",
              },
              success: {
                iconTheme: {
                  primary: "#10B981",
                  secondary: "#fff",
                },
              },
              error: {
                iconTheme: {
                  primary: "#EF4444",
                  secondary: "#fff",
                },
              },
            }}
          />
        </Providers>
      </body>
    </html>
  );
}