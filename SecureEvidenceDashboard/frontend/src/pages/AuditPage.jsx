import { useEffect, useState } from 'react';
import { fetchAudit } from '../api';

function AuditPage() {
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    setLoading(true);
    fetchAudit().then(data => {
      setLogs(data.logs || []);
      setLoading(false);
    }).catch(() => setLoading(false));
  }, []);

  return (
    <div className="page-shell page-audit">
      <div className="page-title">
        <div>
          <h1>Audit Trail</h1>
          <p>Inspect user actions, logins, downloads and system events in one place.</p>
        </div>
      </div>

      <div className="table-card glass-card">
        <table>
          <thead>
            <tr>
              <th>Time</th>
              <th>User</th>
              <th>Action</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr><td colSpan="4">Loading audit history…</td></tr>
            ) : logs.length ? logs.map((log, index) => (
              <tr key={index}>
                <td>{new Date(log.created_at).toLocaleString()}</td>
                <td>{log.username || 'system'}</td>
                <td>{log.action}</td>
                <td><span className={log.status === 'success' ? 'status-success' : 'status-danger'}>{log.status}</span></td>
              </tr>
            )) : (
              <tr><td colSpan="4">No audit entries yet.</td></tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export default AuditPage;
