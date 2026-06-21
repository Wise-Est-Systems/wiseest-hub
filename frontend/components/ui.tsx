// Minimal shadcn-style primitives, hand-written so the build needs no network.
import type { ReactNode } from "react";
import type { Tone } from "@/lib/types";

export function cn(...parts: (string | false | undefined)[]) {
  return parts.filter(Boolean).join(" ");
}

export function Card({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <div className={cn("rounded-2xl border border-line bg-panel p-5 sm:p-6", className)}>
      {children}
    </div>
  );
}

export function SectionTitle({ children }: { children: ReactNode }) {
  return (
    <h2 className="mb-3 text-xs font-semibold uppercase tracking-[0.2em] text-zinc-500">
      {children}
    </h2>
  );
}

const toneText: Record<Tone, string> = {
  green: "text-emerald-400",
  yellow: "text-amber-400",
  red: "text-red-400",
  neutral: "text-zinc-200",
};

export function toneClass(tone: Tone) {
  return toneText[tone] ?? toneText.neutral;
}

export function Badge({ children, tone = "neutral" }: { children: ReactNode; tone?: Tone | string }) {
  const map: Record<string, string> = {
    green: "border-emerald-700 bg-emerald-950 text-emerald-300",
    yellow: "border-amber-700 bg-amber-950 text-amber-300",
    red: "border-red-700 bg-red-950 text-red-300",
    HIGH: "border-red-700 bg-red-950 text-red-300",
    MEDIUM: "border-amber-700 bg-amber-950 text-amber-300",
    LOW: "border-zinc-700 bg-zinc-900 text-zinc-300",
    PROVEN: "border-emerald-700 bg-emerald-950 text-emerald-300",
    PARTIALLY_PROVEN: "border-amber-700 bg-amber-950 text-amber-300",
    UNPROVEN: "border-red-700 bg-red-950 text-red-300",
    neutral: "border-zinc-700 bg-zinc-900 text-zinc-300",
  };
  const cls = map[children as string] ?? map[tone as string] ?? map.neutral;
  return (
    <span className={cn("inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium", cls)}>
      {children}
    </span>
  );
}

type ButtonProps = {
  children: ReactNode;
  onClick?: () => void;
  variant?: "primary" | "ghost" | "danger";
  disabled?: boolean;
  className?: string;
};

export function Button({ children, onClick, variant = "primary", disabled, className }: ButtonProps) {
  const styles: Record<string, string> = {
    primary: "bg-white text-black hover:bg-zinc-200",
    ghost: "border border-line bg-transparent text-zinc-200 hover:bg-zinc-800",
    danger: "border border-red-800 bg-transparent text-red-300 hover:bg-red-950",
  };
  return (
    <button
      onClick={onClick}
      disabled={disabled}
      className={cn(
        "inline-flex items-center justify-center rounded-xl px-4 py-2.5 text-sm font-semibold transition disabled:opacity-40",
        styles[variant],
        className,
      )}
    >
      {children}
    </button>
  );
}
