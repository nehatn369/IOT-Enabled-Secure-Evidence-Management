import { useEffect, useState } from 'react';
import { fetchDashboardData } from '../api';

function DashboardPage() {
  const [status, setStatus] = useState(null);
  const [records, setRecords] = useState([]);
  const [error, setError] = useState('');

  useEffect(() => {
    fetchDashboardData()
      .then(data => {
        setStatus(data.status);
        setRecords(data.records || []);
      })
      .catch(() => setError('Unable to load dashboard data'));
  }, []);

  const total = records.length;
  const tampered = records.filter(item => item.tamper_status === 'Tampered').length;
  const valid = total - tampered;

  return (
    <div className="page-shell page-dashboard">
      <div className="page-title">
        <div>
          <h1>Forensics Command Center</h1>
          <p>Realtime evidence pulse, chain integrity and storage operations.</p>
        </div>
      </div>

      {error && <div className="alert-card alert-danger">{error}</div>}

      <div className="grid-columns">
        <div className="stat-card gradient-cyan">
          <span>Total Records</span>
          <strong>{total}</strong>
        </div>
        <div className="stat-card gradient-magenta">
          <span>Valid Chains</span>
          <strong>{valid}</strong>
        </div>
        <div className="stat-card gradient-orange">
          <span>Tampered Flags</span>
          <strong>{tampered}</strong>
        </div>
        <div className="stat-card gradient-lime">
          <span>Sensor Status</span>
          <strong>{status?.sensor_status || '--'}</strong>
        </div>
      </div>

      <div className="panel-grid">
        <div className="panel-card glass-card">
          <h3>Live Evidence Status</h3>
          <div className="status-row"><span>Camera</span><strong>{status?.camera_status || '--'}</strong></div>
          <div className="status-row"><span>Last Upload</span><strong>{status?.last_upload_time || '--'}</strong></div>
          <div className="status-row"><span>Last File</span><strong>{status?.last_recorded_file || '--'}</strong></div>
        </div>
        <div className="panel-card glass-card">
          <h3>Action Overview</h3>
          <div className="metric-row"><span>Uploaded Files</span><strong>{total}</strong></div>
          <div className="metric-row"><span>Secure Hashes</span><strong>{records.length}</strong></div>
          <div className="metric-row"><span>Blockchain Health</span><strong>{tampered ? 'Attention' : 'Green'}</strong></div>
        </div>
      </div>
    </div>
  );
}

export default DashboardPage;
