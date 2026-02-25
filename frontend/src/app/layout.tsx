import type { Metadata } from "next";
import "./globals.css";
import Navbar from "./_components/Navbar";

export const metadata: Metadata = {
    title: "VN Stock Screener",
    description: "Stock screening and potential analysis for Vietnamese market",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
    return (
        <html lang="vi">
            <body>
                <Navbar />
                <main style={{ minHeight: "calc(100vh - 52px)" }}>
                    {children}
                </main>
            </body>
        </html>
    );
}
