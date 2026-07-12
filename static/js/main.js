document.addEventListener('DOMContentLoaded', () => {
    
    // --- Elements ---
    const recordsBody = document.getElementById('records-body');
    const statDbCount = document.getElementById('stat-db-count');
    const statCloudCount = document.getElementById('stat-cloud-count');
    const statCloudSize = document.getElementById('stat-cloud-size');
    const sensorStatusLabel = document.getElementById('sensor-status-label');
    const webcamFeed = document.getElementById('webcam-feed');
    const webcamOfflineText = document.getElementById('webcam-offline-text');
    const cameraStatusText = document.getElementById('camera-status-text');
    const btnDisarm = document.getElementById('btn-disarm');

    // Modals
    const modals = {
        upload: document.getElementById('upload-modal'),
        decrypt: document.getElementById('decrypt-modal'),
        sensor: document.getElementById('sensor-modal'),
        tamper: document.getElementById('tamper-modal')
    };

    // Buttons
    document.getElementById('btn-upload')?.addEventListener('click', (e) => { e.preventDefault(); openModal('upload'); });
    document.getElementById('btn-decrypt')?.addEventListener('click', (e) => { e.preventDefault(); openModal('decrypt'); });
    document.getElementById('btn-sensor')?.addEventListener('click', (e) => { e.preventDefault(); openModal('sensor'); });
    document.getElementById('btn-tamper')?.addEventListener('click', (e) => { 
        e.preventDefault(); 
        openModal('tamper');
        runTamperCheck();
    });

    // Close Buttons
    document.querySelectorAll('.close-btn').forEach(btn => {
        btn.addEventListener('click', function() {
            this.closest('.modal').style.display = 'none';
        });
    });

    window.addEventListener('click', (e) => {
        if (e.target.classList.contains('modal')) {
            e.target.style.display = 'none';
        }
    });

    function openModal(name) {
        modals[name].style.display = 'flex';
        // Clear previous statuses
        const statusDiv = document.getElementById(`${name}-status`);
        if (statusDiv) statusDiv.innerHTML = '';
        
        if (name === 'decrypt') {
            const decryptSelect = document.getElementById('decrypt-file');
            decryptSelect.innerHTML = '<option value="">Loading cloud files...</option>';
            fetch('/api/cloud-files')
                .then(res => res.json())
                .then(data => {
                    if (data.error || !data.files || data.files.length === 0) {
                        decryptSelect.innerHTML = '<option value="">No files available in cloud</option>';
                    } else {
                        decryptSelect.innerHTML = '<option value="">Select a file to decrypt...</option>';
                        data.files.forEach(f => {
                            decryptSelect.innerHTML += `<option value="${f}">${f}</option>`;
                        });
                    }
                })
                .catch(err => {
                    decryptSelect.innerHTML = '<option value="">Error loading files</option>';
                });
        }
    }

    // --- Init ---
    if (recordsBody) {
        fetchRecords();
        fetchStats();
        fetchAuditLogs();
        setInterval(fetchRecords, 5000);
        setInterval(fetchStats, 5000);
        setInterval(fetchAuditLogs, 5000);
        setInterval(pollSensorStatus, 2000);
    }

    // --- API Calls ---

    function fetchRecords() {
        fetch('/api/records')
            .then(res => res.json())
            .then(data => {
                recordsBody.innerHTML = '';
                if(data.error) {
                    recordsBody.innerHTML = `<tr><td colspan="5" style="text-align:center; color:var(--danger);">${data.error}</td></tr>`;
                    return;
                }
                if(data.length === 0) {
                    recordsBody.innerHTML = '<tr><td colspan="5" style="text-align:center; color:var(--text-muted);">No records found in database.</td></tr>';
                    return;
                }
                data.forEach(r => {
                    recordsBody.innerHTML += `
                        <tr>
                            <td><span style="background:var(--accent); color:var(--bg-dark); padding:2px 8px; border-radius:12px; font-weight:bold; font-size:12px;">${r.case_folder}</span></td>
                            <td>${r.file_name}</td>
                            <td class="hash-col">${r.current_hash}</td>
                            <td>${r.timestamp}</td>
                            <td>${r.uploaded_by}</td>
                        </tr>
                    `;
                });
            })
            .catch(err => console.error('Error fetching records:', err));
    }

    function fetchStats() {
        fetch('/api/stats')
            .then(res => res.json())
            .then(data => {
                if(data.error) {
                    statDbCount.innerText = "Error";
                    statDbCount.style.color = "var(--danger)";
                    statCloudCount.innerText = "Error";
                    statCloudCount.style.color = "var(--danger)";
                    statCloudSize.innerText = "Error";
                    statCloudSize.style.color = "var(--danger)";
                    return;
                }
                statDbCount.innerText = data.db_count;
                statDbCount.style.color = "var(--text-main)";
                statCloudCount.innerText = data.cloud_count;
                statCloudCount.style.color = "var(--text-main)";
                statCloudSize.innerText = data.cloud_size_mb;
                statCloudSize.style.color = "var(--text-main)";
            });
    }

    function fetchAuditLogs() {
        fetch('/api/audit')
            .then(res => res.json())
            .then(data => {
                const auditList = document.getElementById('audit-logs-list');
                if(!auditList) return;
                auditList.innerHTML = '';
                if(data.error || data.length === 0) {
                    auditList.innerHTML = '<li style="color:var(--text-muted); font-size:14px;">No security events recorded.</li>';
                    return;
                }
                data.forEach(log => {
                    let color = 'var(--text-main)';
                    if(log.action.includes('ARMED')) color = '#ffb199';
                    if(log.action.includes('STOPPED')) color = 'var(--danger)';
                    if(log.action.includes('TAMPER')) color = 'var(--accent)';
                    
                    auditList.innerHTML += `
                        <li style="margin-bottom: 10px; padding: 10px; background: rgba(255,255,255,0.05); border-radius: 8px; border-left: 3px solid ${color};">
                            <div style="font-size: 12px; color: var(--text-muted);">${log.timestamp} - ${log.user}</div>
                            <div style="font-size: 14px; font-weight: bold; color: ${color};">${log.action}</div>
                            <div style="font-size: 13px;">${log.details}</div>
                        </li>
                    `;
                });
            });
    }

    function pollSensorStatus() {
        fetch('/api/sensor/status')
            .then(res => res.json())
            .then(data => {
                if(data.status) {
                    sensorStatusLabel.innerText = data.status;
                    if(data.status.includes("Armed")) {
                        sensorStatusLabel.style.color = "#ffb199";
                    } else if (data.status.includes("Idle")) {
                        sensorStatusLabel.style.color = "#4facfe";
                    }
                    
                    // Handle webcam UI
                    if (data.is_armed) {
                        if (webcamFeed.style.display === 'none') {
                            webcamFeed.src = '/video_feed';
                            webcamFeed.style.display = 'block';
                            webcamOfflineText.style.display = 'none';
                            cameraStatusText.innerText = 'Live Feed Active';
                            cameraStatusText.style.color = 'var(--success)';
                            btnDisarm.style.display = 'inline-block';
                        }
                    } else {
                        if (webcamFeed.style.display === 'block') {
                            webcamFeed.src = '';
                            webcamFeed.style.display = 'none';
                            webcamOfflineText.style.display = 'block';
                            cameraStatusText.innerText = 'Offline';
                            cameraStatusText.style.color = '#64748b';
                            btnDisarm.style.display = 'none';
                        }
                    }
                }
            });
    }

    if (btnDisarm) {
        btnDisarm.addEventListener('click', () => {
            btnDisarm.disabled = true;
            fetch('/api/sensor/stop', { method: 'POST' })
            .then(res => res.json())
            .then(data => {
                btnDisarm.disabled = false;
                pollSensorStatus();
                fetchAuditLogs();
            });
        });
    }

    function runTamperCheck() {
        const resultsDiv = document.getElementById('tamper-results');
        resultsDiv.innerHTML = '<p style="color: var(--accent);">Scanning Azure Container & Cross-referencing MySQL Ledger...</p>';
        
        fetch('/api/tamper-check')
            .then(res => res.json())
            .then(data => {
                if(data.error) {
                    resultsDiv.innerHTML = `<p style="color: var(--danger);">Error: ${data.error}</p>`;
                    return;
                }

                if(!data.is_tampered) {
                    resultsDiv.innerHTML = `
                        <div style="text-align: center; padding: 20px;">
                            <div style="font-size: 40px; margin-bottom: 10px;">✅</div>
                            <h3 style="color: var(--success);">System Secure</h3>
                            <p style="color: var(--text-muted); margin-top:5px;">All ledger records perfectly match Azure cloud storage.</p>
                        </div>
                    `;
                } else {
                    let html = `<div style="text-align:center; margin-bottom:20px;">
                        <div style="font-size:40px; margin-bottom:10px;">🚨</div>
                        <h3 style="color: var(--danger);">Evidence Integrity Compromised</h3>
                        <p style="color:var(--text-muted); font-size:14px; margin-top:5px;">The following discrepancies were found between your MySQL ledger and Azure cloud storage.</p>
                    </div>`;
                    
                    if(data.missing_in_cloud.length > 0) {
                        html += `<div class="threat-card">
                            <h4>🔴 CRITICAL: ${data.missing_in_cloud.length} Evidence File(s) Missing from Cloud</h4>
                            <div class="threat-desc">
                                <strong>What happened:</strong> These files exist in the MySQL database ledger but are <strong>no longer present</strong> in Azure Blob Storage. This could indicate unauthorized deletion, accidental removal, or a targeted attack on the evidence repository.
                            </div>
                            <div style="margin-bottom:10px;">
                                <strong style="color:#ff6b8a;">Affected files:</strong>
                                <ul style="margin:8px 0 0 20px; color:var(--text-muted); font-size:13px;">
                                    ${data.missing_in_cloud.map(f => `<li style="margin-bottom:4px;">${f}</li>`).join('')}
                                </ul>
                            </div>
                            <div class="remediation">
                                <strong>🛠 Remediation Steps:</strong><br>
                                1. Check Azure portal Activity Logs for deletion events<br>
                                2. Verify who had access to the storage account<br>
                                3. If local .enc backups exist, re-upload them immediately<br>
                                4. Rotate the Azure Storage Account access keys<br>
                                5. File an incident report documenting the tampering
                            </div>
                        </div>`;
                    }

                    if(data.untracked_in_db.length > 0) {
                        html += `<div class="threat-card" style="border-color: rgba(128,90,213,0.3); background: rgba(128,90,213,0.08);">
                            <h4 style="color:#805ad5;">⚠️ WARNING: ${data.untracked_in_db.length} Untracked File(s) in Cloud</h4>
                            <div class="threat-desc">
                                <strong>What happened:</strong> These files exist in Azure Blob Storage but have <strong>no corresponding record</strong> in the MySQL evidence ledger. This could indicate files uploaded outside the secure pipeline, or a database corruption event.
                            </div>
                            <div style="margin-bottom:10px;">
                                <strong style="color:#805ad5;">Untracked files:</strong>
                                <ul style="margin:8px 0 0 20px; color:var(--text-muted); font-size:13px;">
                                    ${data.untracked_in_db.map(f => `<li style="margin-bottom:4px;">${f}</li>`).join('')}
                                </ul>
                            </div>
                            <div class="remediation">
                                <strong>🛠 Remediation Steps:</strong><br>
                                1. Verify if these files were uploaded manually outside the dashboard<br>
                                2. If legitimate, register them in the database via manual upload<br>
                                3. If unknown, quarantine them and investigate their origin<br>
                                4. Check MySQL logs for any DROP or DELETE statements<br>
                                5. Consider enabling Azure Immutable Storage for write-once protection
                            </div>
                        </div>`;
                    }
                    resultsDiv.innerHTML = html;
                }
                fetchAuditLogs();
            })
            .catch(err => {
                resultsDiv.innerHTML = `<p style="color: var(--danger);">Network Error during Tamper Check.</p>`;
            });
    }

    // --- Forms ---

    // Upload Form
    const uploadForm = document.getElementById('upload-form');
    if (uploadForm) {
        uploadForm.addEventListener('submit', (e) => {
            e.preventDefault();
            
            const submitBtn = document.getElementById('submit-upload');
            const fileInput = document.getElementById('upload-file');
            const password = document.getElementById('upload-password').value;
            const folderName = document.getElementById('upload-folder').value;
            const uploadStatus = document.getElementById('upload-status');
            
            const formData = new FormData();
            formData.append('file', fileInput.files[0]);
            formData.append('password', password);
            formData.append('folderName', folderName);
            
            uploadStatus.innerHTML = '<span style="color:var(--accent)">Encrypting locally and uploading to Azure...</span>';
            submitBtn.disabled = true;
            submitBtn.textContent = 'Processing...';
            
            fetch('/api/upload', { method: 'POST', body: formData })
            .then(res => res.json())
            .then(data => {
                submitBtn.disabled = false;
                submitBtn.textContent = 'Encrypt & Upload';
                if (data.success) {
                    uploadStatus.innerHTML = `<span style="color:var(--success)">${data.message}</span>`;
                    uploadForm.reset();
                    fetchRecords();
                    fetchStats();
                    fetchAuditLogs();
                    setTimeout(() => { modals.upload.style.display = 'none'; }, 2000);
                } else {
                    uploadStatus.innerHTML = `<span style="color:var(--danger)">Error: ${data.error}</span>`;
                }
            })
            .catch(err => {
                submitBtn.disabled = false;
                submitBtn.textContent = 'Encrypt & Upload';
                uploadStatus.innerHTML = `<span style="color:var(--danger)">Network Error</span>`;
            });
        });
    }

    // Decrypt Form
    const decryptForm = document.getElementById('decrypt-form');
    if (decryptForm) {
        decryptForm.addEventListener('submit', (e) => {
            e.preventDefault();
            
            const fileSelect = document.getElementById('decrypt-file');
            const passwordInput = document.getElementById('decrypt-password');
            const decryptStatus = document.getElementById('decrypt-status');
            const submitBtn = document.getElementById('submit-decrypt');
            
            const formData = new FormData();
            formData.append('filename', fileSelect.value);
            formData.append('password', passwordInput.value);
            
            decryptStatus.innerHTML = '<span style="color:var(--accent)">Decrypting... Please wait.</span>';
            submitBtn.disabled = true;
            submitBtn.textContent = 'Decrypting...';
            
            fetch('/api/decrypt', { method: 'POST', body: formData })
            .then(res => {
                if (res.ok) {
                    // Trigger download of the decrypted file
                    const disposition = res.headers.get('Content-Disposition');
                    let filename = fileSelect.value.split('/').pop().replace('.enc', '_decrypted');
                    if (disposition && disposition.indexOf('attachment') !== -1) {
                        var filenameRegex = /filename[^;=\n]*=((['"]).*?\2|[^;\n]*)/;
                        var matches = filenameRegex.exec(disposition);
                        if (matches != null && matches[1]) { 
                          filename = matches[1].replace(/['"]/g, '');
                        }
                    }
                    return res.blob().then(blob => ({ blob, filename }));
                } else {
                    return res.json().then(data => { throw new Error(data.error); });
                }
            })
            .then(({blob, filename}) => {
                submitBtn.disabled = false;
                submitBtn.textContent = 'Decrypt & Download';
                decryptStatus.innerHTML = `<span style="color:var(--success)">Decryption Successful! Downloading...</span>`;
                
                const url = window.URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.style.display = 'none';
                a.href = url;
                a.download = filename;
                document.body.appendChild(a);
                a.click();
                window.URL.revokeObjectURL(url);
                
                decryptForm.reset();
            })
            .catch(err => {
                submitBtn.disabled = false;
                submitBtn.textContent = 'Decrypt & Download';
                decryptStatus.innerHTML = `<span style="color:var(--danger)">Error: ${err.message}</span>`;
            });
        });
    }

    // Sensor Form
    const sensorForm = document.getElementById('sensor-form');
    if (sensorForm) {
        sensorForm.addEventListener('submit', (e) => {
            e.preventDefault();
            
            const submitBtn = sensorForm.querySelector('button');
            const password = document.getElementById('sensor-password').value;
            const folderName = document.getElementById('sensor-folder').value;
            const sensorStatus = document.getElementById('sensor-status');
            
            sensorStatus.innerHTML = '<span style="color:var(--accent)">Initializing Hardware...</span>';
            submitBtn.disabled = true;
            
            fetch('/api/sensor', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ password, folderName })
            })
            .then(res => res.json())
            .then(data => {
                submitBtn.disabled = false;
                if (data.success) {
                    sensorStatus.innerHTML = `<span style="color:var(--success)">${data.message}</span>`;
                    sensorForm.reset();
                    pollSensorStatus();
                    fetchAuditLogs();
                } else {
                    sensorStatus.innerHTML = `<span style="color:var(--danger)">Error: ${data.error}</span>`;
                }
            })
            .catch(err => {
                submitBtn.disabled = false;
                sensorStatus.innerHTML = `<span style="color:var(--danger)">Network Error</span>`;
            });
        });
    }
});
