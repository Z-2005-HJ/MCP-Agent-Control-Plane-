type Props = {
  items: Array<{ label: string; value: string | number }>;
};

export function KpiGrid({ items }: Props) {
  return (
    <div className="kpi-grid">
      {items.map((item) => (
        <article key={item.label} className="kpi-card">
          <p>{item.label}</p>
          <strong>{item.value}</strong>
        </article>
      ))}
    </div>
  );
}

