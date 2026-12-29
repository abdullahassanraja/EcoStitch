/* Human confirmation and brush corrections in original-image coordinates. */
(() => {
  const api = window.ECOSTITCH_API_BASE;
  const byId = id => document.getElementById(id);
  const panel = byId('segmentation-review'), editor = byId('segmentation-editor');
  const context = editor.getContext('2d'), mask = document.createElement('canvas');
  const maskContext = mask.getContext('2d'), tint = document.createElement('canvas');
  const tintContext = tint.getContext('2d', {willReadFrequently: true});
  const category = byId('segmentation-category'), message = byId('segmentation-message');
  const confirm = byId('segmentation-confirm'), confirmLabel = byId('segmentation-confirm-label');
  let state = null, original = null, projectId = null, busy = false, dirty = false, version = 0;
  let drawing = false, previous = null, scheduled = false;

  async function request(path, body, cancellation) {
    const finish = body && !cancellation ? window.EcoWorkflowLoading?.begin(path) : undefined;
    const timeout = AbortSignal.timeout(180000);
    try {
      const response = await fetch(api + path, {method: body ? 'POST' : 'GET',
        headers: body ? {'Content-Type': 'application/json'} : {},
        body: body ? JSON.stringify(body) : undefined, signal: cancellation ? AbortSignal.any([cancellation, timeout]) : timeout});
      const result = await response.json();
      if (!response.ok) throw new Error(typeof result.detail === 'string' ? result.detail : 'Could not save segmentation. Please retry.');
      return result;
    } finally {
      finish?.();
    }
  }

  function ready() {
    return Boolean(state?.confirmed && !dirty && !busy && state.confirmed.panels_supported);
  }

  function controls() {
    panel.querySelectorAll('button,input,select').forEach(element => element.disabled = busy);
    confirm.disabled = busy || !state?.prediction || !category.value;
    editor.setAttribute('aria-disabled', String(busy));
    if (!busy) confirmLabel.textContent = 'Confirm & continue';
  }

  function changed() {
    dirty = true;
    message.textContent = 'You have unsaved corrections. Confirm the category and mask before continuing.';
    controls();
  }

  function draw() {
    scheduled = false;
    if (!original) return;
    context.clearRect(0, 0, editor.width, editor.height);
    context.drawImage(original, 0, 0, editor.width, editor.height);
    tintContext.drawImage(mask, 0, 0, tint.width, tint.height);
    const pixels = tintContext.getImageData(0, 0, tint.width, tint.height);
    for (let i = 0; i < pixels.data.length; i += 4) {
      const alpha = pixels.data[i] > 127 ? 110 : 0;
      pixels.data[i] = 65; pixels.data[i+1] = 220; pixels.data[i+2] = 130; pixels.data[i+3] = alpha;
    }
    tintContext.putImageData(pixels, 0, 0); context.drawImage(tint, 0, 0);
  }

  function redraw() {
    if (!scheduled) { scheduled = true; requestAnimationFrame(draw); }
  }

  async function image(path) {
    const response = await fetch(new URL(path, api).href, {cache: 'no-store'});
    if (!response.ok) throw new Error('Could not load the saved image. Please retry.');
    const url = URL.createObjectURL(await response.blob());
    try { const result = new Image(); result.src = url; await result.decode(); return result; }
    finally { URL.revokeObjectURL(url); }
  }

  async function display(value, ticket) {
    const selected = value.confirmed || value.prediction;
    panel.hidden = false;
    if (!selected) throw new Error('No segmentation is available yet. Regenerate the mask.');
    const [photo, savedMask] = await Promise.all([image(value.original_image_url), image(selected.mask_url)]);
    if (ticket !== version) return;
    state = value; dirty = false;
    original = photo; mask.width = photo.naturalWidth; mask.height = photo.naturalHeight;
    maskContext.drawImage(savedMask, 0, 0);
    const scale = Math.min(1, 1200 / Math.max(mask.width, mask.height));
    editor.width = tint.width = Math.round(mask.width * scale);
    editor.height = tint.height = Math.round(mask.height * scale);
    category.value = selected.category || '';
    const prediction = value.prediction;
    const confidence = prediction.confidence == null ? '' : ` · ${Math.round(prediction.confidence * 100)}% confidence`;
    const detected = Array.from(category.options).find(option => option.value && option.value === prediction.category);
    byId('segmentation-detection').textContent = detected
      ? `Detected: ${detected.textContent}${confidence}${prediction.fallback ? ' · Outline estimated' : ''}`
      : 'No AI category detected. Foreground removal cannot classify garments; choose the category below.';
    byId('segmentation-original-prediction').href = new URL(value.original_prediction.overlay_url, api).href;
    const warnings = {low_confidence: 'The garment category is uncertain.', multiple_garments: 'More than one garment was detected.',
      implausible_mask_area: 'The detected area needs checking.', model_unavailable: 'The garment model is unavailable.',
      no_supported_garment_detected: 'No supported garment was detected.',
      fallback_requires_category_and_mask_review: 'Foreground removal was used. Choose the category and check its outline.'};
    message.textContent = value.confirmed ? (value.confirmed.panels_supported ? '' : 'Mask saved. This category is not supported for automatic panels.') :
      prediction.review_reasons.map(reason => warnings[reason] || 'Check this result carefully.').join(' ') || '';
    document.dispatchEvent(new CustomEvent('eco:segmentation-changed', {detail: value}));
    draw(); controls();
  }

  async function open(garmentId, value) {
    const ticket = ++version;
    state = null; original = null; projectId = garmentId;
    busy = true; panel.hidden = false; message.textContent = 'Loading segmentation…'; controls();
    try {
      value = value || await request(`/garments/${garmentId}/segmentation`);
      if (!value.prediction) value = await request(`/garments/${garmentId}/segmentation/predict`, {strategy: 'auto'});
      if (ticket !== version) return;
      await display(value, ticket);
    } catch (error) { if (ticket === version) message.textContent = error.message; throw error; }
    finally { if (ticket === version) { busy = false; controls(); } }
  }

  panel.querySelectorAll('[data-segmentation-strategy]').forEach(button => button.addEventListener('click', async () => {
    if (!projectId || busy) return;
    const garmentId = projectId, ticket = ++version;
    busy = true; controls(); message.textContent = 'Generating a new mask…';
    try {
      const value = await request(`/garments/${garmentId}/segmentation/predict`, {strategy: button.dataset.segmentationStrategy});
      if (ticket === version) await display(value, ticket);
    } catch (error) { if (ticket === version) message.textContent = error.message; }
    finally { if (ticket === version) { busy = false; controls(); } }
  }));

  category.addEventListener('change', changed);
  byId('segmentation-reset').addEventListener('click', async () => {
    if (state && !busy) {
      const ticket = ++version;
      busy = true; controls();
      try { await display(state, ticket); }
      catch (error) { if (ticket === version) message.textContent = error.message; }
      finally { if (ticket === version) { busy = false; controls(); } }
    }
  });
  confirm.addEventListener('click', async () => {
    if (!state?.prediction || busy || !category.value) return;
    if (ready()) { document.dispatchEvent(new CustomEvent('eco:segmentation-continue')); return; }
    const garmentId = state.garment_id, ticket = ++version;
    let advance = false;
    busy = true; controls(); confirmLabel.textContent = 'Saving…';
    try {
      const value = await request(`/garments/${garmentId}/segmentation/confirm`, {
        prediction_id: state.prediction.id, category: category.value, mask_png: mask.toDataURL('image/png'),
        expected_confirmation_id: state.confirmed?.id || null});
      if (ticket === version) { await display(value, ticket); advance = Boolean(value.confirmed?.panels_supported); }
    } catch (error) { if (ticket === version) message.textContent = error.message; }
    finally { if (ticket === version) { busy = false; controls(); } }
    if (ticket === version && advance && ready()) document.dispatchEvent(new CustomEvent('eco:segmentation-continue'));
  });

  function point(event) {
    const box = editor.getBoundingClientRect();
    return [(event.clientX - box.left) * mask.width / box.width, (event.clientY - box.top) * mask.height / box.height];
  }
  function stroke(event) {
    if (!drawing || busy) return;
    const current = point(event), width = mask.width * Number(byId('segmentation-brush-size').value) / 100;
    maskContext.strokeStyle = maskContext.fillStyle = byId('segmentation-brush-mode').value === 'erase' ? '#000' : '#fff';
    maskContext.lineWidth = width; maskContext.lineCap = 'round';
    maskContext.beginPath(); maskContext.moveTo(...previous); maskContext.lineTo(...current); maskContext.stroke();
    maskContext.beginPath(); maskContext.arc(...current, width/2, 0, Math.PI*2); maskContext.fill();
    previous = current; changed(); redraw();
  }
  editor.addEventListener('pointerdown', event => {
    if (!state || busy || event.button !== 0) return;
    event.preventDefault(); drawing = true; previous = point(event); editor.setPointerCapture(event.pointerId); stroke(event);
  });
  editor.addEventListener('pointermove', stroke);
  for (const name of ['pointerup','pointercancel','lostpointercapture']) editor.addEventListener(name, () => drawing = false);

  window.EcoSegmentation = {open, request, isConfirmed: id => state?.garment_id === id && ready(),
    clear() { ++version; state = null; original = null; projectId = null; dirty = false; busy = false; drawing = false; panel.hidden = true; }};
})();
