// Annotation UI JavaScript
const canvas = document.getElementById('imageCanvas');
const ctx = canvas.getContext('2d');
let image = null;
let boxes = [];
let currentBox = null;
let isDragging = false;
let dragStartX, dragStartY;

// Load and display image
function loadImage(src) {
    return new Promise((resolve, reject) => {
        const img = new Image();
        img.onload = () => {
            // Scale to fit width while preserving aspect ratio
            const maxWidth = window.innerWidth * 0.6;
            const scale = Math.min(1, maxWidth / img.width);
            canvas.width = img.width * scale;
            canvas.height = img.height * scale;
            ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
            image = img;
            resolve(img);
        };
        img.onerror = reject;
        img.src = src;
    });
}

// Drawing functions
function drawBox(box, isSelected) {
    ctx.strokeStyle = isSelected ? '#00ff00' : '#ff0000';
    ctx.lineWidth = 2;
    ctx.strokeRect(box.x, box.y, box.width, box.height);
}

function redraw() {
    if (!image) return;
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.drawImage(image, 0, 0, canvas.width, canvas.height);
    boxes.forEach(box => drawBox(box, box === currentBox));
}

// Box list UI
function updateBoxList() {
    const list = document.getElementById('boxList');
    list.innerHTML = '';
    const template = document.getElementById('boxTemplate');
    
    boxes.forEach((box, idx) => {
        const el = template.content.cloneNode(true);
        const boxDiv = el.querySelector('.box');
        boxDiv.dataset.index = idx;
        
        const typeSelect = el.querySelector('.coin-type');
        typeSelect.value = box.coin_type || 'penny';
        typeSelect.onchange = (e) => {
            box.coin_type = e.target.value;
        };
        
        const yearCheck = el.querySelector('.year-visible');
        yearCheck.checked = box.year_visible || false;
        yearCheck.onchange = (e) => {
            box.year_visible = e.target.checked;
        };
        
        const mintCheck = el.querySelector('.mint-visible');
        mintCheck.checked = box.mint_visible || false;
        mintCheck.onchange = (e) => {
            box.mint_visible = e.target.checked;
        };
        
        el.querySelector('.delete-box').onclick = () => {
            boxes.splice(idx, 1);
            updateBoxList();
            redraw();
        };
        
        list.appendChild(el);
    });
}

// Mouse events for drawing boxes
canvas.onmousedown = (e) => {
    const rect = canvas.getBoundingClientRect();
    dragStartX = e.clientX - rect.left;
    dragStartY = e.clientY - rect.top;
    isDragging = true;
    currentBox = {
        x: dragStartX,
        y: dragStartY,
        width: 0,
        height: 0,
        coin_type: 'penny',
        year_visible: false,
        mint_visible: false
    };
    boxes.push(currentBox);
};

canvas.onmousemove = (e) => {
    if (!isDragging || !currentBox) return;
    const rect = canvas.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;
    
    currentBox.width = x - dragStartX;
    currentBox.height = y - dragStartY;
    
    // Handle negative dimensions
    if (currentBox.width < 0) {
        currentBox.x = x;
        currentBox.width = Math.abs(currentBox.width);
    }
    if (currentBox.height < 0) {
        currentBox.y = y;
        currentBox.height = Math.abs(currentBox.height);
    }
    
    redraw();
};

canvas.onmouseup = () => {
    isDragging = false;
    updateBoxList();
};

// Auto-detection using current OpenCV pipeline
document.getElementById('autoDetectBtn').onclick = async () => {
    try {
        const imageId = new URL(image.src).pathname.split('/').pop();
        const resp = await fetch(`/api/detect/${imageId}`);
        if (!resp.ok) throw new Error('Detection failed');
        const detected = await resp.json();
        
        boxes = detected.boxes.map(b => ({
            x: b.x * canvas.width,
            y: b.y * canvas.height,
            width: b.width * canvas.width,
            height: b.height * canvas.height,
            coin_type: b.coin_type || 'penny',
            year_visible: false,
            mint_visible: false
        }));
        
        redraw();
        updateBoxList();
    } catch (err) {
        alert('Auto-detection failed: ' + err);
    }
};

// Save annotations
document.getElementById('saveBtn').onclick = async () => {
    try {
        const imageId = new URL(image.src).pathname.split('/').pop();
        const annotations = boxes.map(b => ({
            bbox: [b.x / canvas.width, b.y / canvas.height, 
                   b.width / canvas.width, b.height / canvas.height],
            coin_type: b.coin_type,
            year_visible: b.year_visible,
            mint_visible: b.mint_visible
        }));
        
        const resp = await fetch('/api/annotate', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({image_id: imageId, annotations})
        });
        
        if (!resp.ok) throw new Error('Save failed');
        alert('Annotations saved!');
    } catch (err) {
        alert('Save failed: ' + err);
    }
};

// Image upload
document.getElementById('uploadBtn').onclick = async () => {
    const input = document.getElementById('fileInput');
    if (!input.files.length) {
        alert('Choose a file first');
        return;
    }
    
    const form = new FormData();
    form.append('file', input.files[0]);
    
    try {
        const resp = await fetch('/api/upload', {
            method: 'POST',
            body: form
        });
        
        if (!resp.ok) throw new Error('Upload failed');
        const data = await resp.json();
        
        // Load the new image
        await loadImage('/uploads/' + data.filename);
        boxes = [];
        updateBoxList();
    } catch (err) {
        alert('Upload failed: ' + err);
    }
};

// Export dataset
document.getElementById('exportBtn').onclick = async () => {
    try {
        const resp = await fetch('/api/export');
        if (!resp.ok) throw new Error('Export failed');
        
        // Download the zip file
        const blob = await resp.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = 'coin_dataset.zip';
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        window.URL.revokeObjectURL(url);
    } catch (err) {
        alert('Export failed: ' + err);
    }
};
