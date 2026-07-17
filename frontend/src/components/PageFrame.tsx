import { ReactNode } from "react";

type Props = {
  title: string;
  subtitle: string;
  actions?: ReactNode;
  children: ReactNode;
};

export function PageFrame({ title, subtitle, actions, children }: Props) {
  return (
    <section className="page">
      <header className="page-header">
        <div>
          <p className="eyebrow">{subtitle}</p>
          <h2>{title}</h2>
        </div>
        {actions}
      </header>
      <div className="panel">{children}</div>
    </section>
  );
}

