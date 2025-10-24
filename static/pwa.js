document.getElementById('uploadBtn').addEventListener('click', async () => {
  const input = document.getElementById('cameraInput');
  const status = document.getElementById('status');
  if (!input.files.length) { status.textContent = 'No image selected'; return; }
  const form = new FormData();
  form.append('file', input.files[0]);
  status.textContent = 'Uploading...';
  try {
    const resp = await fetch('/upload', { method: 'POST', body: form });
    if (!resp.ok) throw new Error('Upload failed');
    const data = await resp.json();
    status.textContent = `Uploaded. Detected ${data.created.length} coins.`;
  } catch (err) {
    status.textContent = 'Upload error: ' + err;
  }
});

// Service worker registration for PWA
if ('serviceWorker' in navigator) {
  navigator.serviceWorker.register('/static/sw.js').then(() => console.log('SW registered'));
}