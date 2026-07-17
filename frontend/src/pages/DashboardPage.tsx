import { useEffect, useState } from "react";
import { api } from "../api/client";
import { KpiGrid } from "../components/KpiGrid";
import { PageFrame } from "../components/PageFrame";

type Props = { token: string };

export function DashboardPage({ token }: Props) {
  const [status, setStatus] = useState<Record<string, unknown> | null>(null);

  useEffect(() => {
    api.get<Record<string, unknown>>("/ops/status", token).then(setStatus).catch(console.error);
  }, [token]);

  return (
    <PageFrame title="Dashboard / Ops Status" subtitle="Runtime posture">
      <KpiGrid
        items={[
          { label: "DB", value: String(status?.db ?? "loading") },
          { label: "Redis", value: String(status?.redis ?? "loading") },
          { label: "Pending approvals", value: Number(status?.pending_approvals ?? 0) },
          { label: "Failed tool calls", value: Number(status?.recent_failed_tool_calls ?? 0) }
        ]}
      />
      <pre className="json-block">{JSON.stringify(status, null, 2)}</pre>
    </PageFrame>
  );
}

