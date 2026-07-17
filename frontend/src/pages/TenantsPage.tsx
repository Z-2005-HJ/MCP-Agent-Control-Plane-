import { useEffect, useState } from "react";
import { api } from "../api/client";
import { DataTable } from "../components/DataTable";
import { PageFrame } from "../components/PageFrame";

type Props = { token: string };

export function TenantsPage({ token }: Props) {
  const [tenants, setTenants] = useState<Record<string, unknown>[]>([]);
  const [users, setUsers] = useState<Record<string, unknown>[]>([]);
  const [keys, setKeys] = useState<Record<string, unknown>[]>([]);
  const [quota, setQuota] = useState<Record<string, unknown> | null>(null);

  useEffect(() => {
    Promise.all([
      api.get<Record<string, unknown>[]>("/admin/tenants", token),
      api.get<Record<string, unknown>[]>("/tenant/users", token),
      api.get<Record<string, unknown>[]>("/tenant/api-keys", token),
      api.get<Record<string, unknown>>("/tenant/quota", token)
    ])
      .then(([tenantData, userData, keyData, quotaData]) => {
        setTenants(tenantData);
        setUsers(userData);
        setKeys(keyData);
        setQuota(quotaData);
      })
      .catch(console.error);
  }, [token]);

  return (
    <PageFrame title="Tenants / Users / API Keys" subtitle="SaaS and governance boundaries">
      <h3>Tenants</h3>
      <DataTable rows={tenants} />
      <h3>Tenant users</h3>
      <DataTable rows={users} />
      <h3>API keys</h3>
      <DataTable rows={keys} />
      <h3>Quota</h3>
      <pre className="json-block">{JSON.stringify(quota, null, 2)}</pre>
    </PageFrame>
  );
}

