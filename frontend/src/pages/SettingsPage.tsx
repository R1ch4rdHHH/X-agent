// AI Generated Start
import { useQuery } from "@tanstack/react-query";
import { api } from "../lib/api";
import { Button, ShellCard } from "../components/ui";

export function SettingsPage() {
  const { data, refetch, dataUpdatedAt } = useQuery({ queryKey: ["public-config"], queryFn: api.publicConfig });

  return (
    <div className="p-6 lg:p-8">
      <div className="mb-4 flex items-center gap-3">
        <Button variant="ghost" onClick={() => refetch()}>刷新</Button>
        <span className="text-sm text-coffee-700/65">
          刷新于 {new Date(dataUpdatedAt || Date.now()).toLocaleString("zh-CN")}
        </span>
      </div>
      <ShellCard className="p-0 overflow-hidden">
        <pre className="max-h-[70vh] overflow-auto p-5 font-mono text-xs leading-6 text-coffee-900">
          {JSON.stringify(data?.config || {}, null, 2)}
        </pre>
      </ShellCard>
    </div>
  );
}
// AI Generated End
