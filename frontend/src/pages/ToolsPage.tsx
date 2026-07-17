import { FormEvent, useEffect, useState } from "react";
import { api } from "../api/client";
import { DataTable } from "../components/DataTable";
import { PageFrame } from "../components/PageFrame";

type Props = { token: string };

export function ToolsPage({ token }: Props) {
  const [tools, setTools] = useState<Record<string, unknown>[]>([]);
  const [policies, setPolicies] = useState<Record<string, unknown>[]>([]);
  const [toolForm, setToolForm] = useState({
    name: "filesystem.read_file",
    tool_server: "workspace-mcp",
    category: "filesystem",
    risk_level: "medium",
    access_mode: "read_only"
  });
  const [policyForm, setPolicyForm] = useState({
    tool_id: "",
    decision: "require_approval",
    scope: "prod",
    approval_required: true
  });

  const load = async () => {
    const [toolData, policyData] = await Promise.all([
      api.get<Record<string, unknown>[]>("/mcp/tools", token),
      api.get<Record<string, unknown>[]>("/mcp/tool-policies", token)
    ]);
    setTools(toolData);
    setPolicies(policyData);
    if (toolData[0] && !policyForm.tool_id) {
      setPolicyForm((current) => ({ ...current, tool_id: String(toolData[0].id) }));
    }
  };

  useEffect(() => {
    load().catch(console.error);
  }, [token]);

  async function createTool(event: FormEvent) {
    event.preventDefault();
    await api.post("/mcp/tools", toolForm, token);
    await load();
  }

  async function createPolicy(event: FormEvent) {
    event.preventDefault();
    await api.post("/mcp/tool-policies", policyForm, token);
    await load();
  }

  return (
    <PageFrame title="MCP Tools & Policies" subtitle="Registry, governance, and approval rules">
      <div className="split">
        <form className="stack-form" onSubmit={createTool}>
          <h3>Register tool</h3>
          <input value={toolForm.name} onChange={(event) => setToolForm({ ...toolForm, name: event.target.value })} />
          <input value={toolForm.tool_server} onChange={(event) => setToolForm({ ...toolForm, tool_server: event.target.value })} />
          <input value={toolForm.category} onChange={(event) => setToolForm({ ...toolForm, category: event.target.value })} />
          <button>Create tool</button>
        </form>
        <form className="stack-form" onSubmit={createPolicy}>
          <h3>Create policy</h3>
          <select value={policyForm.tool_id} onChange={(event) => setPolicyForm({ ...policyForm, tool_id: event.target.value })}>
            {tools.map((tool) => (
              <option key={String(tool.id)} value={String(tool.id)}>
                {String(tool.name)}
              </option>
            ))}
          </select>
          <select
            value={policyForm.decision}
            onChange={(event) => setPolicyForm({ ...policyForm, decision: event.target.value })}
          >
            <option value="allow">allow</option>
            <option value="deny">deny</option>
            <option value="require_approval">require_approval</option>
          </select>
          <button>Create policy</button>
        </form>
      </div>
      <h3>Registered tools</h3>
      <DataTable rows={tools} />
      <h3>Policies</h3>
      <DataTable rows={policies} />
    </PageFrame>
  );
}

