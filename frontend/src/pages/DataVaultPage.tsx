// AI Generated Start
import { useQuery } from "@tanstack/react-query";
import { api } from "../lib/api";
import { go } from "../lib/router";
import { Button, ShellCard } from "../components/ui";

export function DataVaultPage() {
  const { data, refetch } = useQuery({ queryKey: ["datasources"], queryFn: api.datasources });
  const list = data?.datasources || [];

  return (
    <div className="p-6 lg:p-8">
      <div className="mb-4 flex gap-3">
        <Button variant="ghost" onClick={() => refetch()}>刷新</Button>
        <Button onClick={() => go("/projects/new")}>新建 Run</Button>
      </div>
      <ShellCard className="overflow-hidden p-0">
        <table className="w-full text-left text-sm">
          <thead className="border-b border-coffee-900/8 bg-coffee-900/5 text-xs uppercase tracking-wider text-coffee-700/65">
            <tr>
              <th className="px-4 py-3">ID</th>
              <th className="px-4 py-3">类型</th>
              <th className="px-4 py-3">说明</th>
              <th className="px-4 py-3">操作</th>
            </tr>
          </thead>
          <tbody>
            {!list.length && (
              <tr>
                <td colSpan={4} className="px-4 py-8 text-coffee-700/65">
                  未配置数据源。请在 config.yaml 的 datasources 中添加后重启服务。
                </td>
              </tr>
            )}
            {list.map((ds) => (
              <tr key={ds.id} className="border-t border-coffee-900/6">
                <td className="px-4 py-3 font-mono text-xs">{ds.id}</td>
                <td className="px-4 py-3">{ds.type || "—"}</td>
                <td className="px-4 py-3">{ds.description || ds.path || ds.host || "—"}</td>
                <td className="px-4 py-3">
                  <Button variant="ghost" className="!px-3 !py-1.5 text-xs" onClick={() => go(`/projects/new?ds=${encodeURIComponent(ds.id)}`)}>
                    用于新建 Run
                  </Button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </ShellCard>
    </div>
  );
}
// AI Generated End
