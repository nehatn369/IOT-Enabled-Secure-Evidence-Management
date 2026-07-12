import { NavLink } from 'react-router-dom';

const menu = [
  { path: '/dashboard', label: 'Dashboard' },
  { path: '/evidence', label: 'Evidence' },
  { path: '/blockchain', label: 'Blockchain' },
  { path: '/cloud', label: 'Azure' },
  { path: '/audit', label: 'Audit' },
  { path: '/decrypt', label: 'Decrypt' },
];

function TopNav({ user, onLogout }) {
  return (
    <header className="top-nav">
      <div className="brand-shell">
        <div className="brand-logo">SECURE EVIDENCE</div>
        <div className="brand-tag">Forensic intelligence console</div>
      </div>
      <nav className="nav-links">
        {menu.map(item => (
          <NavLink key={item.path} to={item.path} className={({ isActive }) => isActive ? 'nav-link active' : 'nav-link'}>
            {item.label}
          </NavLink>
        ))}
        {user.role === 'admin' && <NavLink className={({ isActive }) => isActive ? 'nav-link active' : 'nav-link'} to="/users">Users</NavLink>}
      </nav>
      <div className="nav-actions">
        <span className="user-chip">{user.username} • {user.role}</span>
        <button className="btn-ghost" onClick={onLogout}>Logout</button>
      </div>
    </header>
  );
}

export default TopNav;
