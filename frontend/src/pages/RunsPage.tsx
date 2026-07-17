import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api/client";
import { PageFrame } from "../components/PageFrame";

type Props = { token: string };

export function RunsPage({ token }: Props) {
  const [rows, setRows] = useState<Record<string, unknown>[]>([]);

  useEffect(() => {
    api.get<Record<string, unknown>[]>("/runs", token).then(setRows).catch(console.error);
  }, [token]);

  return (
    <PageFrame title="Runs" subtitle="Unified runtime history">
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>external_run_id</th>
              <th>status</th>
              <th>total_tokens</th>
              <th>total_cost</th>
              <th>detail</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={String(row.id)}>
                <td>{String(row.external_run_id)}</td>
                <td>{String(row.status)}</td>
                <td>{String(row.total_tokens)}</td>
                <td>{String(row.total_cost)}</td>
                <td>
                  <Link to={`/runs/${String(row.id)}`}>Open</Link>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </PageFrame>
  );
}

