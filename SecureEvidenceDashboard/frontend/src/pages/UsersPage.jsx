import { useEffect, useState } from 'react';
import { fetchUsers, postUserAction } from '../api';

function UsersPage() {
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(false);
  const [feedback, setFeedback] = useState('');

  useEffect(() => {
    setLoading(true);
    fetchUsers().then(data => {
      setUsers(data.users || []);
      setLoading(false);
    }).catch(() => setLoading(false));
  }, []);

  const runAction = async (action, userId) => {
    const result = await postUserAction({ action, user_id: userId, password: 'Reset123!' });
    setFeedback(result.message || result.error);
    if (!result.error) {
      setUsers(prev => prev.map(user => user.id === userId ? { ...user, role: action === 'make_admin' ? 'admin' : action === 'make_investigator' ? 'investigator' : user.role, is_active: action === 'disable' ? 0 : user.is_active } : user));
    }
  };

  return (
    <div className="page-shell page-users">
      <div className="page-title">
        <div>
          <h1>User Management</h1>
          <p>Admin controls for role, password reset and account status.</p>
        </div>
      </div>
      {feedback && <div className="alert-card alert-info">{feedback}</div>}
      <div className="table-card glass-card">
        <table>
          <thead>
            <tr>
              <th>Username</th>
              <th>Role</th>
              <th>Active</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr><td colSpan="4">Loading users…</td></tr>
            ) : users.length ? users.map(user => (
              <tr key={user.id}>
                <td>{user.username}</td>
                <td>{user.role}</td>
                <td>{user.is_active ? 'Yes' : 'No'}</td>
                <td className="action-row">
                  <button className="btn-small" onClick={() => runAction('make_admin', user.id)}>Admin</button>
                  <button className="btn-small" onClick={() => runAction('make_investigator', user.id)}>Investigator</button>
                  <button className="btn-small btn-warning" onClick={() => runAction('disable', user.id)}>Disable</button>
                  <button className="btn-small btn-danger" onClick={() => runAction('reset_password', user.id)}>Reset PW</button>
                </td>
              </tr>
            )) : (
              <tr><td colSpan="4">No users available.</td></tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export default UsersPage;
