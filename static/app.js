document.getElementById('uploadBtn')?.addEventListener('click', async () => {
  const input = document.getElementById('fileInput');
  if (!input.files.length) {
    alert('pick a file');
    return;
  }
  const form = new FormData();
  form.append('file', input.files[0]);
  const resp = await fetch('/upload', { method: 'POST', body: form });
  if (!resp.ok) {
    alert('upload failed');
    return;
  }
  const data = await resp.json();
  alert('created ' + data.created.length + ' coins');
  window.location.reload();
});
