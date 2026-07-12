const jsonHeaders = { 'Content-Type': 'application/json' };

export async function fetchCurrentUser() {
  const res = await fetch('/api/current_user', { credentials: 'include' });
  return res.json();
}

export async function loginApi(credentials) {
  const res = await fetch('/api/login', {
    method: 'POST',
    headers: jsonHeaders,
    credentials: 'include',
    body: JSON.stringify(credentials),
  });
  return res.json();
}

export async function logoutApi() {
  await fetch('/api/logout', {
    method: 'POST',
    credentials: 'include',
  });
}

export async function fetchDashboardData() {
  const res = await fetch('/api/monitor/status', { credentials: 'include' });
  const status = await res.json();
  const recordRes = await fetch('/api/evidence', { credentials: 'include' });
  const records = await recordRes.json();
  return { status, records: records.records };
}

export async function fetchEvidence(query = '') {
  const res = await fetch(`/api/evidence${query}`, { credentials: 'include' });
  return res.json();
}

export async function fetchBlockchain() {
  const res = await fetch('/api/blockchain', { credentials: 'include' });
  return res.json();
}

export async function fetchBlobs() {
  const res = await fetch('/api/azure/blobs', { credentials: 'include' });
  return res.json();
}

export async function fetchAudit() {
  const res = await fetch('/api/audit', { credentials: 'include' });
  return res.json();
}

export async function fetchUsers() {
  const res = await fetch('/api/users', { credentials: 'include' });
  return res.json();
}

export async function postUserAction(payload) {
  const res = await fetch('/api/users/action', {
    method: 'POST',
    headers: jsonHeaders,
    credentials: 'include',
    body: JSON.stringify(payload),
  });
  return res.json();
}

export async function uploadEvidence(formData) {
  const res = await fetch('/api/upload', {
    method: 'POST',
    credentials: 'include',
    body: formData,
  });
  return res.json();
}

export async function decryptEvidence(formData) {
  const res = await fetch('/api/decrypt', {
    method: 'POST',
    credentials: 'include',
    body: formData,
  });

  if (res.headers.get('content-type')?.includes('application/octet-stream')) {
    const blob = await res.blob();
    const downloadUrl = URL.createObjectURL(blob);
    return { downloadUrl };
  }

  return res.json();
}
