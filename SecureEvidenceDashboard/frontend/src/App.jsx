import { useEffect, useState } from 'react';
import { Navigate, Route, Routes, useNavigate } from 'react-router-dom';
import LoginPage from './pages/LoginPage';
import DashboardPage from './pages/DashboardPage';
import EvidencePage from './pages/EvidencePage';
import CloudPage from './pages/CloudPage';
import BlockchainPage from './pages/BlockchainPage';
import AuditPage from './pages/AuditPage';
import UsersPage from './pages/UsersPage';
import DecryptPage from './pages/DecryptPage';
import TopNav from './components/TopNav';
import { fetchCurrentUser, logoutApi } from './api';

function App() {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    fetchCurrentUser().then(data => {
      if (data?.user) {
        setUser(data.user);
      }
      setLoading(false);
    }).catch(() => setLoading(false));
  }, []);

  const handleLogout = async () => {
    await logoutApi();
    setUser(null);
    navigate('/login');
  };

  if (loading) {
    return <div className="page-shell page-loading">Loading secure dashboard…</div>;
  }

  return (
    <div className="app-shell">
      {user && <TopNav user={user} onLogout={handleLogout} />}
      <main className="app-main">
        <Routes>
          <Route path="/login" element={<LoginPage onLogin={setUser} />} />
          <Route path="/" element={user ? <Navigate to="/dashboard" replace /> : <Navigate to="/login" replace />} />
          <Route path="/dashboard" element={user ? <DashboardPage user={user} /> : <Navigate to="/login" replace />} />
          <Route path="/evidence" element={user ? <EvidencePage /> : <Navigate to="/login" replace />} />
          <Route path="/cloud" element={user ? <CloudPage /> : <Navigate to="/login" replace />} />
          <Route path="/blockchain" element={user ? <BlockchainPage /> : <Navigate to="/login" replace />} />
          <Route path="/audit" element={user ? <AuditPage /> : <Navigate to="/login" replace />} />
          <Route path="/decrypt" element={user ? <DecryptPage /> : <Navigate to="/login" replace />} />
          <Route path="/users" element={user?.role === 'admin' ? <UsersPage /> : <Navigate to="/dashboard" replace />} />
          <Route path="*" element={<Navigate to={user ? '/dashboard' : '/login'} replace />} />
        </Routes>
      </main>
    </div>
  );
}

export default App;
