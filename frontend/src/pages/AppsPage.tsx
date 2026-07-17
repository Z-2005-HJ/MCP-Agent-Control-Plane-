import { FormEvent, useEffect, useState } from "react";
import { api } from "../api/client";
import { DataTable } from "../components/DataTable";
import { PageFrame } from "../components/PageFrame";

type Props = { token: string };

export function AppsPage({ token }: Props) {
  const [rows, setRows] = useState<Record<string, unknown>[]>([]);
  const [form, setForm] = useState({ name: "Ops Agent", slug: "ops-agent", owner: "platform-team" });

  const load = () => api.get<Record<string, unknown>[]>("/agent-apps", token).then(setRows);

  useEffect(() => {
    load().catch(console.error);
  }, [token]);

  async function create(event: FormEvent) {
    event.preventDefault();
    await api.post("/agent-apps", form, token);
    await load();
  }

  return (
    <PageFrame title="Runtime Apps / Agent Apps" subtitle="External application registry">
      <form className="inline-form" onSubmit={create}>
        <input value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} />
        <input value={form.slug} onChange={(event) => setForm({ ...form, slug: event.target.value })} />
        <input value={form.owner} onChange={(event) => setForm({ ...form, owner: event.target.value })} />
        <button>Create app</button>
      </form>
      <DataTable rows={rows} />
    </PageFrame>
  );
}

