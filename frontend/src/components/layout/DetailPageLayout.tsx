// AI Generated Start
import { motion } from "framer-motion";
import type { LucideIcon } from "lucide-react";
import type { PropsWithChildren, ReactNode } from "react";
import { cn } from "../../lib/cn";

const containerVariants = {
  hidden: { opacity: 0 },
  visible: { opacity: 1, transition: { staggerChildren: 0.08 } },
};

const itemVariants = {
  hidden: { y: 16, opacity: 0 },
  visible: { y: 0, opacity: 1, transition: { type: "spring" as const, stiffness: 110 } },
};

export type BreadcrumbItem = {
  label: string;
  onClick?: () => void;
};

export function DetailPageLayout({
  breadcrumbs,
  headerActions,
  title,
  children,
  className,
}: PropsWithChildren<{
  breadcrumbs: BreadcrumbItem[];
  headerActions?: ReactNode;
  title: string;
  className?: string;
}>) {
  return (
    <article
      className={cn(
        "animate-rise-in mx-auto w-full max-w-5xl overflow-hidden rounded-[2rem] border border-ginger-400/20 bg-cream-50/90 shadow-card backdrop-blur-xl",
        className,
      )}
    >
      <motion.div initial="hidden" animate="visible" variants={containerVariants}>
        <header className="flex items-center justify-between gap-4 border-b border-coffee-900/8 bg-coffee-900/[0.03] px-4 py-3 md:px-6">
          <motion.nav variants={itemVariants} className="text-sm text-coffee-700/70" aria-label="面包屑">
            {breadcrumbs.map((item, index) => (
              <span key={`${item.label}-${index}`}>
                {item.onClick ? (
                  <button type="button" className="hover:text-coffee-900 hover:underline" onClick={item.onClick}>
                    {item.label}
                  </button>
                ) : (
                  <span className="text-coffee-900/80">{item.label}</span>
                )}
                {index < breadcrumbs.length - 1 && <span className="mx-2 text-coffee-700/40">/</span>}
              </span>
            ))}
          </motion.nav>
          {headerActions && <motion.div variants={itemVariants} className="flex items-center gap-1">{headerActions}</motion.div>}
        </header>

        <div className="min-w-0 space-y-8 overflow-x-hidden p-6 md:p-8">
          <motion.h1 variants={itemVariants} className="font-display text-3xl font-bold tracking-tight text-coffee-900">
            {title}
          </motion.h1>
          {children}
        </div>
      </motion.div>
    </article>
  );
}

export function MetaInfoGrid({ children, className }: PropsWithChildren<{ className?: string }>) {
  return (
    <motion.div variants={itemVariants} className={cn("grid grid-cols-1 gap-4 text-sm sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4", className)}>
      {children}
    </motion.div>
  );
}

export function MetaInfoItem({
  icon: Icon,
  label,
  children,
  className,
}: PropsWithChildren<{ icon: LucideIcon; label: string; className?: string }>) {
  return (
    <div className={cn("flex items-start gap-3", className)}>
      <Icon className="mt-0.5 h-5 w-5 shrink-0 text-coffee-700/50" aria-hidden />
      <div className="min-w-0">
        <p className="text-coffee-700/65">{label}</p>
        <div className="mt-1 text-coffee-900">{children}</div>
      </div>
    </div>
  );
}

export function DetailSection({
  title,
  badge,
  action,
  icon: Icon,
  children,
}: PropsWithChildren<{
  title: string;
  badge?: string | number;
  action?: ReactNode;
  icon?: LucideIcon;
}>) {
  return (
    <motion.section variants={itemVariants} className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h3 className="flex items-center gap-2 font-semibold text-coffee-900">
          {Icon && <Icon className="h-5 w-5 text-coffee-700/50" />}
          {title}
          {badge !== undefined && (
            <span className="rounded-full bg-coffee-900/8 px-2.5 py-0.5 text-xs font-semibold text-coffee-700">{badge}</span>
          )}
        </h3>
        {action}
      </div>
      {children}
    </motion.section>
  );
}

export function DetailTable({
  columns,
  children,
}: PropsWithChildren<{ columns: string[] }>) {
  return (
    <div className="overflow-x-auto rounded-2xl border border-coffee-900/10 bg-white/40">
      <table className="w-full text-left text-sm">
        <thead>
          <tr className="border-b border-coffee-900/8 bg-coffee-900/[0.04]">
            {columns.map((col) => (
              <th key={col} className="px-4 py-3 text-xs font-semibold uppercase tracking-wide text-coffee-700/65">
                {col}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>{children}</tbody>
      </table>
    </div>
  );
}

export function DetailTableRow({
  children,
  onClick,
}: PropsWithChildren<{ onClick?: () => void }>) {
  const Tag = onClick ? "tr" : "tr";
  return (
    <Tag
      className={cn("border-b border-coffee-900/6 last:border-0", onClick && "cursor-pointer hover:bg-ginger-100/40")}
      onClick={onClick}
    >
      {children}
    </Tag>
  );
}

export function DetailTableCell({
  children,
  className,
  align = "left",
}: PropsWithChildren<{ className?: string; align?: "left" | "right" }>) {
  return (
    <td className={cn("px-4 py-3 text-coffee-900", align === "right" && "text-right", className)}>{children}</td>
  );
}

export function AttachmentCard({
  icon: Icon,
  name,
  meta,
  onClick,
}: {
  icon: LucideIcon;
  name: string;
  meta?: string;
  onClick?: () => void;
}) {
  const body = (
    <>
      <Icon className="h-6 w-6 shrink-0 text-ginger-500" />
      <div className="min-w-0 flex-1">
        <p className="truncate text-sm font-medium text-coffee-900">{name}</p>
        {meta && <p className="text-xs text-coffee-700/60">{meta}</p>}
      </div>
    </>
  );
  if (onClick) {
    return (
      <button
        type="button"
        onClick={onClick}
        className="flex w-full items-center gap-3 rounded-xl border border-coffee-900/10 bg-coffee-900/[0.03] p-3 text-left transition hover:bg-ginger-100/50"
      >
        {body}
      </button>
    );
  }
  return <div className="flex items-center gap-3 rounded-xl border border-coffee-900/10 bg-coffee-900/[0.03] p-3">{body}</div>;
}

export { itemVariants };
// AI Generated End
