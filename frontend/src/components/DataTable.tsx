type Row = Record<string, unknown>;

type Props = {
  rows: Row[];
};

export function DataTable({ rows }: Props) {
  if (rows.length === 0) {
    return <div className="empty">No records found.</div>;
  }

  const columns = Object.keys(rows[0]);
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            {columns.map((column) => (
              <th key={column}>{column}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, rowIndex) => (
            <tr key={rowIndex}>
              {columns.map((column) => (
                <td key={column}>{renderValue(row[column])}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function renderValue(value: unknown) {
  if (value === null || value === undefined) {
    return "—";
  }
  if (typeof value === "object") {
    return <pre className="inline-json">{JSON.stringify(value, null, 2)}</pre>;
  }
  return String(value);
}

