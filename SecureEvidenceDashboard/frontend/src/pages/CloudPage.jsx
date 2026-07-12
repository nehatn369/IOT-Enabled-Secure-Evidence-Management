import { useEffect, useState } from 'react';
import { fetchBlobs } from '../api';

function CloudPage() {
  const [blobs, setBlobs] = useState([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    setLoading(true);
    fetchBlobs().then(data => {
      setBlobs(data.blobs || []);
      setLoading(false);
    }).catch(() => setLoading(false));
  }, []);

  return (
    <div className="page-shell page-cloud">
      <div className="page-title">
        <div>
          <h1>Azure Storage</h1>
          <p>Manage blobs in a futuristic, holographic operations center.</p>
        </div>
      </div>

      <div className="table-card glass-card">
        <table>
          <thead>
            <tr>
              <th>Name</th>
              <th>Size</th>
              <th>Updated</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr><td colSpan="3">Fetching Azure blobs…</td></tr>
            ) : blobs.length ? blobs.map(blob => (
              <tr key={blob.name}>
                <td>{blob.name}</td>
                <td>{(blob.size / 1024 / 1024).toFixed(2)} MB</td>
                <td>{new Date(blob.last_modified).toLocaleString()}</td>
              </tr>
            )) : (
              <tr><td colSpan="3">No storage objects found.</td></tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export default CloudPage;
