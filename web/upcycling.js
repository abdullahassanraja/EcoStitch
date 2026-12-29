/* Saved-project timeline. The review services remain authoritative. */
(() => {
  const timeline = document.getElementById('upcycling-timeline');
  const viewport = timeline.parentElement;
  const title = document.getElementById('capture-title');
  const upload = document.getElementById('saved-upload');
  const labels = ['Upload', 'Garment', 'Measurements', 'Damage', 'Fabric', 'Panels', 'Products', 'Preview', 'Finish'];
  const screens = ['capture-screen', 'capture-screen', 'measurements-screen', 'damage-screen', 'fabric-screen',
    'panels-screen', 'recommendations-screen', 'product-preview-screen', 'project-finish-screen'];
  const reviewKeys = ['segmentation_confirmation_id', 'measurement_confirmation_id', 'damage_confirmation_id',
    'fabric_confirmation_id', 'panel_confirmation_id'];
  const reviews = [null, window.EcoSegmentation, window.EcoMeasurements, window.EcoDamage, window.EcoFabric, window.EcoPanels];
  const workflow = () => window.EcoWorkflowProject;
  let stage = -1, saved = null, completed = 0, version = 0, projectId = null;

  const loading = document.getElementById('workflow-inference');
  const loadingStatus = document.getElementById('workflow-inference-status');
  const loadingTip = document.getElementById('workflow-inference-tip');
  const captureTip = document.getElementById('capture-inference-tip');
  const tasks = {
    segmentation: ['Finding the garment outline…', 'You can paint in fabric the outline misses.', 'Check hems and straps when reviewing the outline.'],
    measurements: ['Finding garment landmarks…', 'Quick mode uses a standard garment size.', 'For calibrated measurements, place the marker on the same flat surface as the fabric.'],
    damage: ['Checking for visible damage…', 'Check seams and pocket edges during your inspection.', 'You can mark missed damage and remove false detections.'],
    fabric: ['Estimating fabric appearance…', 'Use the care label to confirm the fabric type.', 'Choose Unknown if the label is missing and you are unsure.'],
    'cutting-review': ['Creating your fabric preview…', 'The preview uses fabric from verified placements.', 'Check grain direction and physical dimensions before cutting.']
  };
  const pending = new Map();
  let tipInterval;
  function updateLoading() {
    clearInterval(tipInterval);
    const current = Array.from(pending.values()).reverse().find(entry=>entry.stage===stage);
    loading.hidden = !current;
    captureTip.textContent = '';
    loadingTip.textContent = '';
    if (!current) return;
    const [title, ...tips] = current.copy;
    loadingStatus.textContent = title;
    let index = 0;
    const rotate = () => {
      const tip = tips[index++ % tips.length];
      loadingTip.textContent = tip;
      captureTip.textContent = tip;
    };
    rotate();
    tipInterval = setInterval(rotate, 6500);
  }
  window.EcoWorkflowLoading = {
    begin(path) {
      const task = path.match(/\/garments\/[^/]+\/(segmentation|measurements|damage|fabric)\/predict$/)?.[1]
        || (path.endsWith('/cutting-review') ? 'cutting-review' : null);
      if (stage < 0 || !task) return;
      const ticket = Symbol(task);
      pending.set(ticket,{stage,copy:tasks[task]});
      updateLoading();
      return () => { pending.delete(ticket); updateLoading(); };
    }
  };

  function completedStages(project, cuttingConfirmed = false) {
    if (!project?.image_url) return 0;
    let count = 1;
    for (const key of reviewKeys) {
      if (!project[key]) return count;
      count++;
    }
    if (!project.computed_panels?.length) return 5;
    if (!project.selected_product) return count;
    if (!cuttingConfirmed) return 7;
    return project.status === 'upcycled' ? 9 : 8;
  }

  const mobile = document.createElement('label');
  mobile.className = 'workflow-mobile';
  const mobileText = document.createElement('span');
  const mobileSelect = document.createElement('select');
  mobileSelect.setAttribute('aria-label', 'Go to a completed upcycling step');
  mobile.append(mobileText, mobileSelect);
  const list = document.createElement('ol');
  timeline.append(list, mobile);
  const buttons = labels.map((label, index) => {
    const item = document.createElement('li');
    const button = document.createElement('button');
    button.type = 'button';
    const dot = document.createElement('span');
    dot.className = 'workflow-dot';
    dot.setAttribute('aria-hidden', 'true');
    button.append(dot, label);
    button.addEventListener('click', () => navigate(index));
    item.append(button);
    list.append(item);
    const option = new Option(label, String(index));
    mobileSelect.add(option);
    return {button, dot, option};
  });
  mobileSelect.addEventListener('change', () => {
    navigate(Number(mobileSelect.value));
    mobileSelect.value = String(stage);
  });

  function render() {
    if (stage < 0) return;
    const limit = reviews[stage] && !reviews[stage].isConfirmed(projectId) ? Math.min(completed, stage) : completed;
    buttons.forEach(({button, dot, option}, index) => {
      const done = index < limit;
      button.disabled = index === stage || index > limit || (index === limit && index < stage);
      if (saved?.status==='upcycled' && index===8 && stage!==8) button.disabled=false;
      if (!saved) button.disabled = true;
      button.classList.toggle('done', done);
      if (index === stage) button.setAttribute('aria-current', 'step');
      else button.removeAttribute('aria-current');
      dot.textContent = done ? '✓' : '';
      option.disabled = button.disabled && index !== stage;
    });
    mobileText.textContent = `Step ${stage + 1} of ${labels.length}`;
    mobileSelect.value = String(stage);
  }

  function navigate(index) {
    render();
    if (!buttons[index]?.button.disabled && saved) workflow()?.open(index, {...saved,workflowHistorical:saved.status==='upcycled'&&completed<8});
  }

  async function savedPosition(project) {
    let cutting = false;
    if (completedStages(project) === 7) {
      try {
        const review = await window.EcoSegmentation.request(`/garments/${project.id}/cutting-review`);
        cutting = Boolean(review.confirmed && review.preview?.product_id === project.selected_product?.id);
      } catch (_) {}
    }
    return {count:completedStages(project,cutting),cutting};
  }
  window.EcoWorkflowResume = async project => {
    const {count,cutting}=await savedPosition(project);
    return {stage:project.status==='upcycled'?8:Math.max(1,Math.min(8,count)),
      project:{...project,workflowHistorical:project.status==='upcycled'&&!cutting}};
  };

  async function load() {
    const id = workflow()?.id(), token = ++version;
    if (!id) return;
    try {
      const value = await window.EcoSegmentation.request(`/local/garments/${id}`);
      const {count} = await savedPosition(value);
      if (token !== version || workflow()?.id() !== id || stage < 0) return;
      saved = value;
      completed = count;
      render();
    } catch (_) {
      if (token === version) { saved = null; completed = 0; render(); }
    }
  }

  function sync() {
    const active = viewport.querySelector('.screen.active-screen')?.id;
    let next = screens.indexOf(active);
    if (next === 0 && upload.hidden && title.textContent === 'Confirm garment') next = 1;
    const id = workflow()?.id();
    if (next === stage && id === projectId) return;
    if (id !== projectId) { saved = null; completed = 0; }
    stage = next; projectId = id;
    if (stage === 8 && saved?.id === id && window.EcoCutting?.isConfirmed(id)) completed = completedStages(saved, true);
    viewport.classList.toggle('workflow-active', stage >= 0);
    timeline.hidden = stage < 0;
    updateLoading();
    if (stage < 0 || !id) ++version;
    else load();
    render();
  }

  const observer = new MutationObserver(sync);
  viewport.querySelectorAll('.screen').forEach(screen => observer.observe(screen, {attributes:true, attributeFilter:['class']}));
  observer.observe(title, {subtree:true, childList:true, characterData:true});
  observer.observe(upload, {attributes:true, attributeFilter:['hidden']});
  ['change','input','pointerup','focusin'].forEach(name=>viewport.addEventListener(name,render));
  document.addEventListener('eco:impact-changed', () => { if(stage >= 0)load(); });
  sync();
})();
