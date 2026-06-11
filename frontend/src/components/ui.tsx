// AI Generated Start
import clsx from "clsx";
import type { ButtonHTMLAttributes, HTMLAttributes, PropsWithChildren } from "react";

export function ShellCard({ children, className = "", ...props }: PropsWithChildren<HTMLAttributes<HTMLElement>>) {
  return (
    <section
      className={clsx(
        "animate-rise-in rounded-[2rem] border border-ginger-400/20 bg-cream-50/95 p-5 shadow-card backdrop-blur-xl",
        className,
      )}
      {...props}
    >
      {children}
    </section>
  );
}

export function Button({
  children,
  className = "",
  variant = "primary",
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: "primary" | "secondary" | "ghost" }) {
  return (
    <button
      className={clsx(
        "rounded-full px-5 py-2.5 text-sm font-semibold transition duration-300 disabled:cursor-not-allowed disabled:opacity-45",
        variant === "primary" &&
          "bg-ginger-400 text-coffee-900 shadow-ginger hover:-translate-y-0.5 hover:bg-ginger-300",
        variant === "secondary" &&
          "border border-coffee-900/12 bg-cream-50 text-coffee-900 hover:-translate-y-0.5 hover:bg-ginger-50",
        variant === "ghost" && "text-coffee-900 hover:bg-coffee-900/8",
        className,
      )}
      {...props}
    >
      {children}
    </button>
  );
}

export function StatusPill({ tone = "idle", children }: PropsWithChildren<{ tone?: string }>) {
  return (
    <span
      className={clsx(
        "inline-flex items-center gap-2 rounded-full border px-3 py-1 text-xs font-semibold",
        tone === "running" && "border-ginger-500/30 bg-ginger-50 text-coffee-900",
        tone === "review" && "border-rust-500/30 bg-rust-500/10 text-rust-500",
        tone === "done" && "border-emerald-700/20 bg-emerald-100 text-emerald-800",
        tone === "idle" && "border-coffee-900/10 bg-cream-100 text-coffee-700",
      )}
    >
      <span className="h-1.5 w-1.5 rounded-full bg-current" />
      {children}
    </span>
  );
}

export function Field({
  label,
  value,
  onChange,
  placeholder,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
}) {
  return (
    <label className="grid gap-2 text-sm font-semibold text-coffee-900">
      {label}
      <input
        className="rounded-2xl border border-coffee-900/12 bg-white/65 px-4 py-3 text-sm outline-none transition focus:border-ginger-500 focus:ring-4 focus:ring-ginger-400/20"
        value={value}
        onChange={(event) => onChange(event.target.value)}
        placeholder={placeholder}
      />
    </label>
  );
}
// AI Generated End
