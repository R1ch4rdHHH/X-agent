// AI Generated Start
import type { PropsWithChildren } from "react";
import { ShellCard } from "../../components/ui";
import { cn } from "../../lib/cn";

export function TabPanel({
  embedded,
  children,
  className,
}: PropsWithChildren<{ embedded?: boolean; className?: string }>) {
  if (embedded) {
    return (
      <div className={cn("min-w-0 max-w-full overflow-hidden rounded-2xl border border-coffee-900/10 bg-white/45 p-5", className)}>
        {children}
      </div>
    );
  }
  return (
    <ShellCard className={cn("min-w-0 max-w-full overflow-hidden p-5", className)}>{children}</ShellCard>
  );
}
// AI Generated End
