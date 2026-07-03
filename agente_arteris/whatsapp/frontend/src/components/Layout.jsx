import { NavLink, Outlet } from 'react-router-dom';

const links = [
  { to: '/dashboard', label: 'Dashboard', icon: '◈' },
  { to: '/conversas', label: 'Conversas', icon: '✉' },
  { to: '/configuracoes', label: 'Configurações', icon: '⚙' },
  { to: '/testador', label: 'Testador', icon: '✨' },
];

export default function Layout() {
  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">A</div>
          <div>
            <div className="brand-title">Arteris SSH</div>
            <div className="brand-subtitle">Agente IA · WhatsApp</div>
          </div>
        </div>

        <nav className="nav">
          {links.map((link) => (
            <NavLink
              key={link.to}
              to={link.to}
              className={({ isActive }) => (isActive ? 'active' : undefined)}
            >
              <span className="nav-icon">{link.icon}</span>
              {link.label}
            </NavLink>
          ))}
        </nav>

        <div className="sidebar-footer">
          Smart Sustainable Highways
          <br />
          BR-101/RJ · Agente especialista
        </div>
      </aside>

      <main className="main">
        <Outlet />
      </main>
    </div>
  );
}
