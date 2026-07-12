import { useEffect, useState } from 'react';
import { fetchEvidence } from '../api';

function EvidencePage() {
  const [records, setRecords] = useState([]);
  const [query, setQuery] = useState('');
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    setLoading(true);
    fetchEvidence(query)
      .then(data => {
        setRecords(data.records || []);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  }, [query]);

  return (
    <div className="page-shell page-evidence">
      <div className="page-title">
        <div>
          <h1>Evidence Ledger</h1>
          <p>Browse, filter, and verify chain records with a vibrant command surface.</p>
        </div>
      </div>

      <div className="search-panel glass-card">
        <input type="text" value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Search by file name, user or date" />
      </div>

      <div className="table-card glass-card">
        <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>File</th>
              <th>Uploader</th>
              <th>Timestamp</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr><td colSpan="5">Loading evidence records…</td></tr>
            ) : records.length ? records.map(record => (
              <tr key={record.id}>
                <td>{record.id}</td>
                <td>{record.file_name}</td>
                <td>{record.uploaded_by}</td>
                <td>{record.timestamp}</td>
                <td><span className={`status-chip ${record.tamper_status === 'Tampered' ? 'status-danger' : 'status-success'}`}>{record.tamper_status}</span></td>
              </tr>
            )) : (
              <tr><td colSpan="5">No evidence matches your criteria.</td></tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export default EvidencePage;
