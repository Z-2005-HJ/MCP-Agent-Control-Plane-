import { FormEvent, useEffect, useState } from "react";
import { api } from "../api/client";
import { DataTable } from "../components/DataTable";
import { PageFrame } from "../components/PageFrame";

type Props = { token: string };

export function ModelsPage({ token }: Props) {
  const [endpoints, setEndpoints] = useState<Record<string, unknown>[]>([]);
  const [policies, setPolicies] = useState<Record<string, unknown>[]>([]);
  const [rules, setRules] = useState<Record<string, unknown>[]>([]);
  const [endpointForm, setEndpointForm] = useState({
    provider: "openai",
    model_name: "gpt-4.1",
    base_url: "https://api.openai.com/v1"
  });

  const load = async () => {
    const [e, p, r] = await Promise.all([
      api.get<Record<string, unknown>[]>("/models/endpoints", token),
      api.get<Record<string, unknown>[]>("/models/policies", token),
      api.get<Record<string, unknown>[]>("/models/routing-rules", token)
    ]);
    setEndpoints(e);
    setPolicies(p);
    setRules(r);
  };

  useEffect(() => {
    load().catch(console.error);
  }, [token]);

  async function submitEndpoint(event: FormEvent) {
    event.preventDefault();
    await api.post("/models/endpoints", endpointForm, token);
    await load();
  }

  return (
    <PageFrame title="Model Endpoints / Policies" subtitle="Routing, fallback, and budget controls">
      <form className="inline-form" onSubmit={submitEndpoint}>
        <input value={endpointForm.provider} onChange={(event) => setEndpointForm({ ...endpointForm, provider: event.target.value })} />
        <input value={endpointForm.model_name} onChange={(event) => setEndpointForm({ ...endpointForm, model_name: event.target.value })} />
        <input value={endpointForm.base_url} onChange={(event) => setEndpointForm({ ...endpointForm, base_url: event.target.value })} />
        <button>Create endpoint</button>
      </form>
      <h3>Endpoints</h3>
      <DataTable rows={endpoints} />
      <h3>Policies</h3>
      <DataTable rows={policies} />
      <h3>Routing rules</h3>
      <DataTable rows={rules} />
    </PageFrame>
  );
}

