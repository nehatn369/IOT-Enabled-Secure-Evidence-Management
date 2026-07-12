import { useEffect, useState } from 'react';
import { fetchBlockchain } from '../api';

function BlockchainPage() {
  const [records, setRecords] = useState([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    setLoading(true);
    fetchBlockchain().then(data => {
      setRecords(data.records || []);
      setLoading(false);
    }).catch(() => setLoading(false));
  }, []);

  return (
    <div className="page-shell page-blockchain">
      <div className="page-title">
        <div>
          <h1>Blockchain Verification</h1>
          <p>Visualize chain continuity with neon verification markers.</p>
        </div>
      </div>

      <div className="table-card glass-card">
        <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>File</th>
              <th>Status</th>
              <th>Current Hash</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr><td colSpan="4">Verifying chain...</td></tr>
            ) : records.length ? records.map(record => (
              <tr key={record.id}>
                <td>{record.id}</td>
                <td>{record.file_name}</td>
                <td><span className={record.status === 'VALID' ? 'status-success' : 'status-danger'}>{record.status}</span></td>
                <td>{record.current_hash.slice(0, 20)}…</td>
              </tr>
            )) : (
              <tr><td colSpan="4">No blockchain records available.</td></tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export default BlockchainPage;
