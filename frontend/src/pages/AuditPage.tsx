import { useEffect, useState } from "react";
import { api } from "../api/client";
import { DataTable } from "../components/DataTable";
import { PageFrame } from "../components/PageFrame";

type Props = { token: string };

export function AuditPage({ token }: Props) {
  const [rows, setRows] = useState<Record<string, unknown>[]>([]);

  useEffect(() => {
    api.get<Record<string, unknown>[]>("/tenant/audit-events", token).then(setRows).catch(console.error);
  }, [token]);

  return (
    <PageFrame title="Audit Events" subtitle="Every governance action and runtime decision">
      <DataTable rows={rows} />
    </PageFrame>
  );
}

