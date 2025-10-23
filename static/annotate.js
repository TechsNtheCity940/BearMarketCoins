let canvas = document.getElementById('canvas');
let ctx = canvas.getContext('2d');
let img = new Image();
let boxes = [];
let current = null;

document.getElementById('loadBtn').addEventListener('click', async () => {
  const sel = document.getElementById('imageSelect');
  const id = sel.value;
  const r = await fetch(`/api/images/${id}`);
  const js = await r.json();
  img.src = js.url;
  img.onload = () => {
    canvas.width = img.width;
    canvas.height = img.height;
    ctx.drawImage(img,0,0);
    boxes = [];
  }
});

canvas.addEventListener('mousedown', (e) => {
  const rect = canvas.getBoundingClientRect();
  current = {x: e.clientX - rect.left, y: e.clientY - rect.top, w:0, h:0};
});
canvas.addEventListener('mousemove', (e) => {
  if (!current) return;
  const rect = canvas.getBoundingClientRect();
  current.w = (e.clientX - rect.left) - current.x;
  current.h = (e.clientY - rect.top) - current.y;
  redraw();
});
canvas.addEventListener('mouseup', () => {
  // keep current until saved
});

function redraw(){
  ctx.clearRect(0,0,canvas.width,canvas.height);
  ctx.drawImage(img,0,0);
  ctx.strokeStyle = 'red'; ctx.lineWidth = 2;
  boxes.forEach(b=> ctx.strokeRect(b.x,b.y,b.w,b.h));
  if (current) { ctx.strokeRect(current.x,current.y,current.w,current.h); }
}

document.getElementById('saveBox').addEventListener('click', ()=>{
  if (!current) return alert('draw a box');
  const cls = document.getElementById('classInput').value || 'coin';
  const yearVis = document.getElementById('yearVisible').checked;
  boxes.push({x:current.x,y:current.y,w:current.w,h:current.h,cls,yearVis});
  current = null; redraw();
});

document.getElementById('saveAnn').addEventListener('click', async ()=>{
  const sel = document.getElementById('imageSelect');
  const image_id = sel.value;
  const payload = {labels: boxes};
  const resp = await fetch(`/api/annotations`, {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({image_id, labels: payload})});
  if (resp.ok) alert('saved'); else alert('save failed');
});

document.getElementById('exportBtn').addEventListener('click', async ()=>{
  const r = await fetch('/api/export_dataset');
  if (!r.ok) return alert('export failed');
  const blob = await r.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a'); a.href = url; a.download='dataset.zip'; a.click();
});

// load images into select on page load
fetch('/api/images').then(r=>r.json()).then(js=>{
  const sel = document.getElementById('imageSelect');
  js.images.forEach(i=>{ const opt = document.createElement('option'); opt.value=i.id; opt.textContent=i.filename; sel.appendChild(opt); });
});
