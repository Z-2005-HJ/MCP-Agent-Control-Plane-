import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { api } from "../api/client";
import { DataTable } from "../components/DataTable";
import { PageFrame } from "../components/PageFrame";

type Props = { token: string };

export function RunDetailPage({ token }: Props) {
  const { runId } = useParams();
  const [run, setRun] = useState<Record<string, unknown> | null>(null);
  const [trace, setTrace] = useState<Record<string, unknown>[]>([]);
  const [spans, setSpans] = useState<Record<string, unknown>[]>([]);
  const [toolCalls, setToolCalls] = useState<Record<string, unknown>[]>([]);
  const [modelCalls, setModelCalls] = useState<Record<string, unknown>[]>([]);

  useEffect(() => {
    if (!runId) return;
    Promise.all([
      api.get<Record<string, unknown>>(`/runs/${runId}`, token),
      api.get<Record<string, unknown>[]>(`/runs/${runId}/trace`, token),
      api.get<Record<string, unknown>[]>(`/runs/${runId}/spans`, token),
      api.get<Record<string, unknown>[]>(`/runs/${runId}/tool-calls`, token),
      api.get<Record<string, unknown>[]>(`/runs/${runId}/model-calls`, token)
    ])
      .then(([runData, traceData, spanData, toolData, modelData]) => {
        setRun(runData);
        setTrace(traceData);
        setSpans(spanData);
        setToolCalls(toolData);
        setModelCalls(modelData);
      })
      .catch(console.error);
  }, [runId, token]);

  return (
    <PageFrame title="Run Detail" subtitle={runId ?? "Run"}>
      <pre className="json-block">{JSON.stringify(run, null, 2)}</pre>
      <h3>Trace</h3>
      <DataTable rows={trace} />
      <h3>Spans</h3>
      <DataTable rows={spans} />
      <h3>Tool calls</h3>
      <DataTable rows={toolCalls} />
      <h3>Model calls</h3>
      <DataTable rows={modelCalls} />
    </PageFrame>
  );
}

