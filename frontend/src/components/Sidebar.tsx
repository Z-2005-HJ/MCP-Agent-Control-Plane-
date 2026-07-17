import { NavLink } from "react-router-dom";
import type { NavItem } from "../types";

type Props = {
  items: NavItem[];
};

export function Sidebar({ items }: Props) {
  return (
    <aside className="sidebar">
      <div className="brand">
        <p className="eyebrow">Governance</p>
        <h1>MCP Agent Control Plane</h1>
      </div>
      <nav>
        {items.map((item) => (
          <NavLink
            key={item.path}
            to={item.path}
            className={({ isActive }) => (isActive ? "nav-link active" : "nav-link")}
          >
            {item.label}
          </NavLink>
        ))}
      </nav>
    </aside>
  );
}

