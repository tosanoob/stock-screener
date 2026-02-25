"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";

const NAV_LINKS = [
    { href: "/", label: "Screener" },
    { href: "/backtest", label: "Backtest" },
    { href: "/setup", label: "⚙️ Setup" },
];

export default function Navbar() {
    const pathname = usePathname();

    return (
        <nav
            style={{
                background: "var(--bg-surface)",
                borderBottom: "1px solid var(--bg-border)",
                padding: "0 24px",
                display: "flex",
                alignItems: "center",
                height: "52px",
                gap: "8px",
            }}
        >
            <Link
                href="/"
                style={{
                    fontWeight: 700,
                    fontSize: "16px",
                    color: "var(--accent-green)",
                    textDecoration: "none",
                    marginRight: "24px",
                }}
            >
                📈 VN Screener
            </Link>

            {NAV_LINKS.map(({ href, label }) => {
                const isActive = pathname === href;
                return (
                    <Link
                        key={href}
                        href={href}
                        style={{
                            color: isActive ? "var(--text-primary)" : "var(--text-muted)",
                            fontSize: "14px",
                            textDecoration: "none",
                            padding: "6px 12px",
                            borderRadius: "6px",
                            background: isActive ? "var(--bg-surface-2)" : "transparent",
                            transition: "color 0.15s, background 0.15s",
                        }}
                    >
                        {label}
                    </Link>
                );
            })}
        </nav>
    );
}
