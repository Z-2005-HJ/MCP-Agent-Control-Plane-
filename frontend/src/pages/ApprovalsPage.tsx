import { useEffect, useState } from "react";
import { api } from "../api/client";
import { DataTable } from "../components/DataTable";
import { PageFrame } from "../components/PageFrame";

type Props = { token: string };

export function ApprovalsPage({ token }: Props) {
  const [rows, setRows] = useState<Record<string, unknown>[]>([]);

  const load = () => api.get<Record<string, unknown>[]>("/approvals", token).then(setRows);

  useEffect(() => {
    load().catch(console.error);
  }, [token]);

  return (
    <PageFrame title="Approvals" subtitle="Human gate for risky MCP activity">
      <div className="action-row">
        {rows
          .filter((item) => item.status === "pending")
          .slice(0, 3)
          .map((item) => (
            <button
              key={String(item.id)}
              onClick={async () => {
                await api.post(`/approvals/${String(item.id)}/approve`, { reason: "approved from console" }, token);
                await load();
              }}
            >
              Approve {String(item.id).slice(0, 8)}
            </button>
          ))}
      </div>
      <DataTable rows={rows} />
    </PageFrame>
  );
}

