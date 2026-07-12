import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { loginApi } from '../api';

function LoginPage({ onLogin }) {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  const submit = async (event) => {
    event.preventDefault();
    setLoading(true);
    setError('');
    const result = await loginApi({ username, password });
    setLoading(false);

    if (result.error) {
      setError(result.error);
      return;
    }

    onLogin(result.user);
    navigate('/dashboard');
  };

  return (
    <div className="page-shell page-login">
      <div className="login-card glass-card">
        <div className="login-brand">Evidence Guardian</div>
        <div className="login-copy">Secure access required to view forensic evidence and audit trails.</div>
        <form onSubmit={submit} className="login-form">
          <label>
            Username
            <input value={username} onChange={(e) => setUsername(e.target.value)} placeholder="Username" />
          </label>
          <label>
            Password
            <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} placeholder="Password" />
          </label>
          {error && <div className="form-error">{error}</div>}
          <button className="btn-primary" disabled={loading}>{loading ? 'Signing in…' : 'Sign In'}</button>
        </form>
        <div className="login-footer">Authorized personnel only. All actions are logged.</div>
      </div>
    </div>
  );
}

export default LoginPage;
