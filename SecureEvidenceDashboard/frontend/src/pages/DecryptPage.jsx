import { useState, useEffect } from 'react';
import { decryptEvidence } from '../api';

function DecryptPage() {
  const [cloudFiles, setCloudFiles] = useState([]);
  const [selectedFile, setSelectedFile] = useState(null);
  const [password, setPassword] = useState('');
  const [message, setMessage] = useState('');
  const [downloadUrl, setDownloadUrl] = useState('');
  const [loading, setLoading] = useState(false);
  const [fetchingFiles, setFetchingFiles] = useState(true);

  // Fetch cloud files on component mount
  useEffect(() => {
    fetchCloudFiles();
  }, []);

  const fetchCloudFiles = async () => {
    try {
      setFetchingFiles(true);
      const response = await fetch('/api/evidence/cloud-files', {
        method: 'GET',
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        }
      });

      if (response.ok) {
        const data = await response.json();
        setCloudFiles(data.cloud_files || []);
        setMessage('');
      } else {
        setMessage('Failed to load cloud files');
      }
    } catch (error) {
      console.error('Error fetching cloud files:', error);
      setMessage('Error loading cloud files');
    } finally {
      setFetchingFiles(false);
    }
  };

  const submit = async (event) => {
    event.preventDefault();
    
    if (!selectedFile) {
      setMessage('Select an encrypted file from the cloud first.');
      return;
    }
    
    if (!password) {
      setMessage('Enter your decryption password.');
      return;
    }

    setLoading(true);
    setMessage('');
    setDownloadUrl('');

    try {
      // Download and decrypt the file
      const response = await fetch(selectedFile.blob_uri, {
        method: 'GET',
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        }
      });

      if (!response.ok) {
        throw new Error('Failed to download file');
      }

      const blob = await response.blob();
      const formData = new FormData();
      formData.append('file', blob);
      formData.append('password', password);

      const result = await decryptEvidence(formData);
      setLoading(false);

      if (result.downloadUrl) {
        setDownloadUrl(result.downloadUrl);
        setMessage('✓ File decrypted successfully! Click the link below to download.');
        return;
      }

      setMessage(result.error || 'Unable to decrypt file.');
    } catch (error) {
      console.error('Error:', error);
      setMessage('Error processing file. Please try again.');
      setLoading(false);
    }
  };

  return (
    <div className="page-shell page-decrypt">
      <div className="page-title">
        <div>
          <h1>🔓 Decrypt Evidence</h1>
          <p>Securely decrypt your encrypted evidence files from the cloud.</p>
        </div>
      </div>

      <div className="form-card glass-card">
        {fetchingFiles ? (
          <div className="loading-state">Loading cloud files...</div>
        ) : (
          <form onSubmit={submit}>
            <label className="form-label">
              <span>📁 Select Encrypted File from Cloud</span>
              <select 
                value={selectedFile ? selectedFile.blob_name : ''} 
                onChange={(e) => {
                  const file = cloudFiles.find(f => f.blob_name === e.target.value);
                  setSelectedFile(file);
                }}
                className="form-select"
              >
                <option value="">-- Choose a file --</option>
                {cloudFiles.map((file) => (
                  <option key={file.id} value={file.blob_name}>
                    {file.blob_name.split('/').pop()} ({(file.file_size / 1024 / 1024).toFixed(2)} MB)
                  </option>
                ))}
              </select>
            </label>

            <label className="form-label">
              <span>🔑 Decryption Password</span>
              <input 
                type="password" 
                value={password} 
                onChange={(e) => setPassword(e.target.value)} 
                placeholder="Enter your decryption password"
                className="form-input"
              />
            </label>

            <button 
              className="btn-primary btn-decrypt" 
              type="submit" 
              disabled={loading || !selectedFile}
            >
              {loading ? '⏳ Decrypting…' : '🔓 Decrypt File'}
            </button>
          </form>
        )}

        {message && (
          <div className={`alert-card ${message.includes('successfully') || message.startsWith('✓') ? 'alert-success' : 'alert-error'}`}>
            {message}
          </div>
        )}

        {downloadUrl && (
          <div className="download-link-container">
            <a href={downloadUrl} download className="download-link-btn">
              ⬇️ Download Decrypted File
            </a>
          </div>
        )}

        {!fetchingFiles && cloudFiles.length === 0 && (
          <div className="empty-state">
            <p>📦 No encrypted files found in your cloud storage.</p>
            <p>Upload files first to decrypt them here.</p>
          </div>
        )}
      </div>
    </div>
  );
}

export default DecryptPage;
