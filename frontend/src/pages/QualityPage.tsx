import { useEffect, useState } from "react";
import { api } from "../api/client";
import { DataTable } from "../components/DataTable";
import { PageFrame } from "../components/PageFrame";

type Props = { token: string };

export function QualityPage({ token }: Props) {
  const [evalRuns, setEvalRuns] = useState<Record<string, unknown>[]>([]);
  const [results, setResults] = useState<Record<string, unknown>[]>([]);
  const [badCases, setBadCases] = useState<Record<string, unknown>[]>([]);

  useEffect(() => {
    Promise.all([
      api.get<Record<string, unknown>[]>("/eval/runs", token),
      api.get<Record<string, unknown>[]>("/eval/results", token),
      api.get<Record<string, unknown>[]>("/bad-cases", token)
    ])
      .then(([evalData, resultData, badCaseData]) => {
        setEvalRuns(evalData);
        setResults(resultData);
        setBadCases(badCaseData);
      })
      .catch(console.error);
  }, [token]);

  return (
    <PageFrame title="Bad Cases / Eval Results" subtitle="Replay, review, and failure analysis">
      <h3>Eval runs</h3>
      <DataTable rows={evalRuns} />
      <h3>Eval results</h3>
      <DataTable rows={results} />
      <h3>Bad cases</h3>
      <DataTable rows={badCases} />
    </PageFrame>
  );
}

