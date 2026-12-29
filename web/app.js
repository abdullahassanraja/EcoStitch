/**
 * EcoStitch — Web Interactive Application Engine
 * Supports Flash / Splash Screen, Dashboard Navigation, Camera Viewfinder,
 * and Photo Upload with Zero Overlap.
 */

document.addEventListener('eco:authenticated', ({detail}) => {
  const api = window.ECOSTITCH_API_BASE;
  // DOM Elements: Flash Screen
  const flashScreen = document.getElementById('flash-screen');
  const flashSkipBtn = document.getElementById('flash-skip-btn');
  const btnReplaySplash = document.getElementById('btn-replay-splash');

  // DOM Elements: Navigation & Screens
  const homeScreen = document.getElementById('home-screen');
  const captureScreen = document.getElementById('capture-screen');

  const btnStartTransformation = document.getElementById('btn-start-transformation');
  const btnBackToHome = document.getElementById('btn-back-to-home');
  const ctrlToggleScreen = document.getElementById('ctrl-toggle-screen');
  const ctrlSampleDemo = document.getElementById('ctrl-sample-demo');
  const workspaceNavigation = document.getElementById('workspace-navigation');
  const workspaceMenu = document.getElementById('workspace-menu');
  let showAllProjects = false;
  let projectLoadVersion = 0;

  const btnViewSizeChart = document.getElementById('btn-view-size-chart');

  // Size Chart Bottom Sheet Elements
  const sizeChartOverlay = document.getElementById('size-chart-overlay');
  const sizeChartBackdrop = document.getElementById('size-chart-backdrop');
  const btnCloseSizeChart = document.getElementById('btn-close-size-chart');
  const sizeChartTableWrap = document.getElementById('size-chart-table-wrap');
  const sizeChartTitle = document.getElementById('size-chart-title');

  let selectedGarmentType = null;
  let selectedSizeLabel = null;

  const GARMENT_LABELS = {
    't_shirt': 'T-shirt',
    'sweater': 'Sweater',
    'pants': 'Pants',
    'jeans': 'Jeans',
    'maxi_dress': 'Maxi Dress'
  };


  // DOM Elements: Capture Screen
  const btnTakePhoto = document.getElementById('btn-take-photo');
  const btnUploadPhoto = document.getElementById('btn-upload-photo');
  const filePickerInput = document.getElementById('file-picker-input');
  const videoStream = document.getElementById('camera-video-stream');
  const previewImg = document.getElementById('captured-preview-img');
  const diagonalBg = document.getElementById('diagonal-bg');
  const btnRetake = document.getElementById('btn-retake');
  const confirmationCard = document.getElementById('confirmation-card');
  const confirmFilename = document.getElementById('confirm-filename');
  const statusClock = document.getElementById('status-clock');

  let activeMediaStream = null;
  let isCameraStreaming = false;
  let flashTimeout = null;

  // Realtime Status Bar Clock
  function updateClock() {
    const now = new Date();
    let hours = now.getHours();
    const minutes = String(now.getMinutes()).padStart(2, '0');
    if (statusClock) {
      statusClock.textContent = `${hours}:${minutes}`;
    }
  }
  updateClock();
  setInterval(updateClock, 20000);

  // =========================================================================
  // 1. FLASH / SPLASH SCREEN LIFECYCLE
  // =========================================================================
  function dismissFlashScreen() {
    if (flashScreen) {
      flashScreen.classList.add('fade-out');
    }
  }

  function startFlashTimer() {
    if (flashTimeout) clearTimeout(flashTimeout);
    flashTimeout = setTimeout(() => {
      dismissFlashScreen();
    }, 2200);
  }

  // Auto dismiss after 2.2s
  startFlashTimer();

  if (flashSkipBtn) {
    flashSkipBtn.addEventListener('click', (e) => {
      e.stopPropagation();
      dismissFlashScreen();
    });
  }

  if (flashScreen) {
    flashScreen.addEventListener('click', dismissFlashScreen);
  }

  // Replay Splash
  if (btnReplaySplash) {
    btnReplaySplash.addEventListener('click', () => {
      flashScreen.classList.remove('fade-out');
      const loaderBar = flashScreen.querySelector('.flash-loader-bar');
      if (loaderBar) {
        loaderBar.style.animation = 'none';
        void loaderBar.offsetWidth; // Reflow
        loaderBar.style.animation = 'progress-fill 2s cubic-bezier(0.4, 0, 0.2, 1) forwards';
      }
      startFlashTimer();
    });
  }

  // =========================================================================
  // 2. SCREEN NAVIGATION (Home -> Capture)
  // =========================================================================
  function hideAllScreens() {
    if(document.getElementById('tryon-screen').classList.contains('active-screen')){
      document.dispatchEvent(new Event('eco:tryon-leave'));
    }
    document.querySelectorAll('.screen').forEach(scr => {
      if (scr) scr.classList.remove('active-screen');
    });
  }

  function selectWorkspacePage(page) {
    for (const button of workspaceNavigation.querySelectorAll('button')) {
      if (button.dataset.tab === page) button.setAttribute('aria-current', 'page');
      else button.removeAttribute('aria-current');
    }
  }

  function showHomeScreen(allProjects = false) {
    if(!phone.matches)setWorkspaceMenu(true);
    showAllProjects = allProjects === true;
    selectWorkspacePage(showAllProjects ? 'projects' : 'home');
    document.getElementById('dashboard-title').textContent = showAllProjects ? 'My Projects' : 'Dashboard';
    document.getElementById('dashboard-stats').hidden = showAllProjects;
    document.getElementById('recent-projects-heading').hidden = showAllProjects;
    homeScreen.querySelector('.screen-content').scrollTop = 0;
    stopCameraStream();
    hideAllScreens();
    if (homeScreen) homeScreen.classList.add('active-screen');
    loadLocalProjects();
  }

  function showCaptureScreen() {
    document.getElementById('saved-upload').hidden = true;
    hideAllScreens();
    if (captureScreen) captureScreen.classList.add('active-screen');
  }

  function beginNewProject() {
    setWorkspaceMenu(false);
    resetCaptureScreen();
    selectedGarmentType = null;
    selectedSizeLabel = null;
    ++panelsRequestVersion;
    currentCanonicalPanels = [];
    currentPanelsData = [];
    currentPhotoRegions = [];
    highlightedPanel = null;
    panelsMockupImg.removeAttribute('src');
    showCaptureScreen();
  }

  // Home CTA -> Capture
  if (btnStartTransformation) {
    btnStartTransformation.addEventListener('click', beginNewProject);
  }

  btnBackToHome?.addEventListener('click', showHomeScreen);

  // Top Control Bar Screen Toggle
  if (ctrlToggleScreen) {
    ctrlToggleScreen.addEventListener('click', () => {
      if (homeScreen && homeScreen.classList.contains('active-screen')) {
        beginNewProject();

      } else {
        showHomeScreen();
      }
    });
  }

  const phone = window.matchMedia('(max-width: 760px)');
  const workspaceFrame = workspaceNavigation.parentElement;
  function setWorkspaceMenu(open) {
    workspaceMenu.setAttribute('aria-expanded', String(open));
    workspaceNavigation.classList.toggle('is-open', phone.matches && open);
    workspaceFrame.classList.toggle('sidebar-collapsed', !phone.matches && !open);
  }
  setWorkspaceMenu(!phone.matches&&homeScreen.classList.contains('active-screen'));
  phone.addEventListener('change', () => setWorkspaceMenu(!phone.matches&&homeScreen.classList.contains('active-screen')));
  workspaceMenu.addEventListener('click', () => setWorkspaceMenu(workspaceMenu.getAttribute('aria-expanded') !== 'true'));
  document.addEventListener('keydown', event => {
    if (phone.matches && event.key === 'Escape' && workspaceMenu.getAttribute('aria-expanded') === 'true') {
      setWorkspaceMenu(false);
      workspaceMenu.focus();
    }
  });
  workspaceNavigation.addEventListener('click', event => {
    const button = event.target.closest('[data-tab]');
    if (!button) return;
    if (phone.matches) setWorkspaceMenu(false);
    switch (button.dataset.tab) {
      case 'home': showHomeScreen(); break;
      case 'projects': showHomeScreen(true); break;
      case 'try-on': setWorkspaceMenu(false); break;
      case 'green':
        stopCameraStream();
        hideAllScreens();
        selectWorkspacePage('green');
        document.getElementById('green-screen').classList.add('active-screen');
        document.dispatchEvent(new Event('eco:green-open'));
        break;
    }
  });
  document.getElementById('workspace-logo').addEventListener('click', event => {
    event.preventDefault();
    setWorkspaceMenu(false);
    showHomeScreen();
  });
  document.getElementById('view-all-projects').addEventListener('click', event => {
    event.preventDefault();
    showHomeScreen(true);
  });

  // =========================================================================
  // 2B. SIZE CHART BOTTOM SHEET MODAL
  // =========================================================================
  if (btnViewSizeChart) {
    btnViewSizeChart.addEventListener('click', () => {
      openSizeChartModal(selectedGarmentType || 't_shirt');
    });
  }

  if (btnCloseSizeChart) {
    btnCloseSizeChart.addEventListener('click', closeSizeChartModal);
  }

  if (sizeChartBackdrop) {
    sizeChartBackdrop.addEventListener('click', closeSizeChartModal);
  }

  async function openSizeChartModal(garmentType) {
    if (sizeChartOverlay) sizeChartOverlay.style.display = 'flex';
    if (sizeChartTitle) {
      sizeChartTitle.textContent = `${GARMENT_LABELS[garmentType] || 'Garment'} Size Chart`;
    }
    if (sizeChartTableWrap) {
      sizeChartTableWrap.innerHTML = '<div class="size-chart-loading">Loading size standards...</div>';
    }

    try {
      const response = await fetch(`${api}/local/sizes/${garmentType}`, {signal:AbortSignal.timeout(10000)});
      if (!response.ok) throw new Error('Size chart unavailable');
      renderSizeChartTable(await response.json());
    } catch (error) {
      sizeChartTableWrap.textContent='Could not load the local size chart. Check the backend and reopen this chart.';
    }
  }

  function closeSizeChartModal() {
    if (sizeChartOverlay) sizeChartOverlay.style.display = 'none';
  }

  function renderFallbackSizeChartTable(garmentType) {
    let headers = ['Size', 'Chest', 'Length', 'Shoulder'];
    let rows = [];

    if (garmentType === 'pants' || garmentType === 'jeans') {
      headers = ['Size', 'Waist', 'Inseam', 'Hip'];
      rows = [
        ['S', '28-30"', '30"', '36-38"'],
        ['M', '31-33"', '31"', '39-41"'],
        ['L', '34-36"', '32"', '42-44"'],
        ['XL', '37-39"', '32"', '45-47"'],
        ['XXL', '40-42"', '33"', '48-50"']
      ];
    } else if (garmentType === 'maxi_dress') {
      headers = ['Size', 'Bust', 'Waist', 'Length'];
      rows = [
        ['XS', '31-32"', '24-25"', '54"'],
        ['S', '33-34"', '26-27"', '55"'],
        ['M', '35-36"', '28-29"', '56"'],
        ['L', '37-39"', '30-32"', '57"'],
        ['XL', '40-42"', '33-35"', '58"']
      ];
    } else {
      rows = [
        ['S', '36-38"', '27"', '17"'],
        ['M', '39-41"', '28"', '18"'],
        ['L', '42-44"', '29"', '19"'],
        ['XL', '45-47"', '30"', '20"'],
        ['XXL', '48-50"', '31"', '21"']
      ];
    }
    buildTableHtml(headers, rows);
  }

  function renderSizeChartTable(data) {
    if (!data || data.length === 0) return renderFallbackSizeChartTable(selectedGarmentType);
    const dimKeys = new Set();
    data.forEach(row => {
      if (row.dimensions) {
        Object.keys(row.dimensions).forEach(k => dimKeys.add(k));
      }
    });

    const dimList = Array.from(dimKeys);
    const headers = ['Size', ...dimList.map(k => k.replaceAll('_', ' '))];
    const rows = data.map(row => {
      const sizeVal = row.size_label || '';
      const dims = row.dimensions || {};
      const rowVals = dimList.map(k => dims[k] ? `${dims[k]}` : '-');
      return [sizeVal, ...rowVals];
    });

    buildTableHtml(headers, rows);
  }

  function buildTableHtml(headers, rows) {
    let html = '<table class="size-chart-table"><thead><tr>';
    headers.forEach(h => { html += `<th>${h}</th>`; });
    html += '</tr></thead><tbody>';
    rows.forEach(r => {
      html += '<tr>';
      r.forEach(val => { html += `<td>${val}</td>`; });
      html += '</tr>';
    });
    html += '</tbody></table>';
    if (sizeChartTableWrap) sizeChartTableWrap.innerHTML = html;
  }

  // =========================================================================
  // 3. CAMERA & CAPTURE LOGIC
  // =========================================================================
  function stopCameraStream() {
    if (activeMediaStream) {
      activeMediaStream.getTracks().forEach(track => track.stop());
      activeMediaStream = null;
    }
    if (videoStream) {
      videoStream.style.display = 'none';
    }
    isCameraStreaming = false;
  }

  if (btnTakePhoto) {
    btnTakePhoto.addEventListener('click', async () => {
      if (!isCameraStreaming) {
        const revision = captureRevision;
        try {
          const stream = await navigator.mediaDevices.getUserMedia({
            video: { facingMode: 'environment', width: { ideal: 1920 }, height: { ideal: 1440 } },
            audio: false
          });

          if (revision !== captureRevision) {
            stream.getTracks().forEach(track => track.stop());
            return;
          }
          activeMediaStream = stream;
          videoStream.srcObject = stream;
          videoStream.style.display = 'block';
          previewImg.style.display = 'none';
          diagonalBg.style.display = 'none';
          isCameraStreaming = true;
          btnTakePhoto.querySelector('span').textContent = 'Snap picture';
          btnRetake.style.display = 'none';
          if (confirmationCard) confirmationCard.style.display = 'none';

        } catch (err) {
          if (revision !== captureRevision) return;
          stopCameraStream();
          uploadStateCard.style.display = 'block';
          stateReady.style.display = 'none';
          stateFailure.style.display = 'block';
          failureReasonText.textContent = 'Camera unavailable. Upload a photo instead.';
          btnRetryUpload.hidden = true;
        }
      } else {
        // Snap frame to canvas
        const canvas = document.createElement('canvas');
        canvas.width = videoStream.videoWidth || 800;
        canvas.height = videoStream.videoHeight || 600;
        const ctx = canvas.getContext('2d');
        ctx.drawImage(videoStream, 0, 0, canvas.width, canvas.height);
        const dataUrl = canvas.toDataURL('image/jpeg', 0.92);

        stopCameraStream();
        displayCapturedImage(dataUrl, 'garment_capture.jpg', '1.8 MB');
        btnTakePhoto.querySelector('span').textContent = 'Take photo';
      }
    });
  }

  function optimizeImageResolution(dataUrl, maxDimension = 1280) {
    return new Promise((resolve) => {
      const img = new Image();
      img.onload = () => {
        let w = img.width;
        let h = img.height;
        if (w <= maxDimension && h <= maxDimension) {
          return resolve(dataUrl);
        }
        if (w > h) {
          h = Math.round((h * maxDimension) / w);
          w = maxDimension;
        } else {
          w = Math.round((w * maxDimension) / h);
          h = maxDimension;
        }
        const canvas = document.createElement('canvas');
        canvas.width = w;
        canvas.height = h;
        const ctx = canvas.getContext('2d');
        ctx.drawImage(img, 0, 0, w, h);
        resolve(canvas.toDataURL('image/jpeg', 0.92));
      };
      img.onerror = () => resolve(dataUrl);
      img.src = dataUrl;
    });
  }

  if (btnUploadPhoto && filePickerInput) {
    btnUploadPhoto.addEventListener('click', () => {
      filePickerInput.value = '';
      filePickerInput.click();
    });

    filePickerInput.addEventListener('change', () => selectPhoto(filePickerInput.files[0]));
    const drop = document.getElementById('viewfinder');
    drop.addEventListener('dragover', event => {
      event.preventDefault();
      drop.classList.add('file-over');
    });
    drop.addEventListener('dragleave', () => drop.classList.remove('file-over'));
    drop.addEventListener('drop', event => {
      event.preventDefault();
      drop.classList.remove('file-over');
      if (event.dataTransfer.files.length === 1) selectPhoto(event.dataTransfer.files[0]);
    });
  }

  function selectPhoto(file) {
    if (!file) return;
    if (!['image/jpeg','image/png','image/webp'].includes(file.type) || file.size > 20 * 1024 * 1024) {
      uploadStateCard.style.display = 'block';
      stateReady.style.display = 'none';
      stateFailure.style.display = 'block';
      btnRetryUpload.hidden = true;
      failureReasonText.textContent = 'Choose a JPG, PNG or WebP image under 20 MB.';
      return;
    }
    resetCaptureScreen();
    const revision = captureRevision;
    const reader = new FileReader();
    reader.onload = async () => {
      const optimized = await optimizeImageResolution(reader.result);
      if (revision !== captureRevision) return;
      displayCapturedImage(optimized, file.name, `${(optimized.length * 0.75 / (1024 * 1024)).toFixed(1)} MB`);
    };
    reader.onerror = () => {
      if (revision !== captureRevision) return;
      uploadStateCard.style.display = 'block';
      stateReady.style.display = 'none';
      stateFailure.style.display = 'block';
      btnRetryUpload.hidden = true;
      failureReasonText.textContent = 'Could not open the photo. Choose another file.';
    };
    reader.readAsDataURL(file);
  }


  // Local persistence is provided by the API
  const uploadStateCard = document.getElementById('upload-state-card');
  const stateReady = document.getElementById('state-ready');
  const btnTriggerUpload = document.getElementById('btn-trigger-upload');
  const stateUploading = document.getElementById('state-uploading');
  const uploadFilename = document.getElementById('upload-filename');
  const stateSuccess = document.getElementById('state-success');
  const successGarmentIdBadge = document.getElementById('success-garment-id-badge');
  const stateFailure = document.getElementById('state-failure');
  const failureReasonText = document.getElementById('failure-reason-text');
  const btnRetryUpload = document.getElementById('btn-retry-upload');

  // AI Loading Screen Elements
  const aiLoadingModal = document.getElementById('ai-loading-modal');
  const aiTechStatusText = document.getElementById('ai-tech-status-text');

  // Preprocessed Result View Elements
  const preprocessedResultView = document.getElementById('preprocessed-result-view');
  const cutoutCanvasContainer = document.getElementById('cutout-canvas-container');
  const cutoutDisplayImg = document.getElementById('cutout-display-img');
  const btnShowCutout = document.getElementById('btn-show-cutout');
  const btnShowOriginal = document.getElementById('btn-show-original');
  const resultGarmentIdText = document.getElementById('result-garment-id-text');
  const resultScaleStatus = document.getElementById('result-scale-status');
  const viewfinder = document.getElementById('viewfinder');
  const captureActionsBar = document.getElementById('capture-actions-bar');

  let captureRevision = 0;
  let currentCapturedData = null;
  let activeGarmentId = null;
  let processedCutoutUrl = null;
  let originalCapturedUrl = null;

  // Display the selected photo and start the first review.
  function displayCapturedImage(srcUrl, filename, fileSize) {
    resetCaptureScreen();
    activeGarmentId = null; processedCutoutUrl = null;
    currentCapturedData = { srcUrl, filename, fileSize };
    originalCapturedUrl = srcUrl;
    previewImg.src = srcUrl;
    previewImg.style.display = 'block';
    diagonalBg.style.display = 'none';
    btnRetake.style.display = 'flex';

    if (viewfinder) viewfinder.style.display = 'block';
    if (preprocessedResultView) preprocessedResultView.style.display = 'none';
    if (captureActionsBar) captureActionsBar.style.display = 'none';

    if (uploadStateCard) {
      uploadStateCard.style.display = 'block';
      stateReady.style.display = 'block';
      stateUploading.style.display = 'none';
      stateSuccess.style.display = 'none';
      stateFailure.style.display = 'none';
    }
    prefetchSegmentation();
  }

  if (btnTriggerUpload) {
    btnTriggerUpload.addEventListener('click', () => {
      startAILoadingAndPipeline();
    });
  }

  if (btnRetryUpload) {
    btnRetryUpload.addEventListener('click', () => {
      startAILoadingAndPipeline();
    });
  }

  // Helper: Convert DataURL to Blob
  function dataURItoBlob(dataURI) {
    const byteString = atob(dataURI.split(',')[1]);
    const mimeString = dataURI.split(',')[0].split(':')[1].split(';')[0];
    const ab = new ArrayBuffer(byteString.length);
    const ia = new Uint8Array(ab);
    for (let i = 0; i < byteString.length; i++) {
      ia[i] = byteString.charCodeAt(i);
    }
    return new Blob([ab], { type: mimeString });
  }

  let captureRequest = null;
  let pendingSegmentation = null;
  let pipelineRunning = false;
  function prefetchSegmentation() {
    if (pendingSegmentation) return pendingSegmentation;
    const controller = new AbortController();
    captureRequest = controller;
    pendingSegmentation = executeFullPipeline(controller.signal).then(
      data => ({data}), error => ({error})
    );
    return pendingSegmentation;
  }

  async function executeFullPipeline(signal) {
    aiTechStatusText.textContent = 'Saving photo…';
    if (!activeGarmentId) {
      const upload = await fetch(api+'/local/garments', {
        method:'POST', headers:{'Content-Type':'application/json'},
        body:JSON.stringify({image_data:currentCapturedData.srcUrl,garment_type:selectedGarmentType || 't_shirt',size_label:selectedSizeLabel || 'M'}),
        signal:AbortSignal.any([signal, AbortSignal.timeout(30000)])
      });
      if (!upload.ok) throw new Error('Could not save the garment locally. Check the backend and image file.');
      const garment = await upload.json();
      signal.throwIfAborted();
      activeGarmentId = garment.id;
    }
    aiTechStatusText.textContent = 'Finding the garment outline…';
    return window.EcoSegmentation.request(`/garments/${activeGarmentId}/segmentation/predict`, {strategy:'auto'}, signal);
  }

  async function startAILoadingAndPipeline() {
    if (!currentCapturedData || pipelineRunning) return;
    pipelineRunning = true;
    const revision = captureRevision;
    btnRetryUpload.hidden = false;
    aiLoadingModal.style.display = 'flex';
    try {
      const [{data,error}] = await Promise.all([
        prefetchSegmentation(), new Promise(resolve => setTimeout(resolve, 3000))
      ]);
      if (revision !== captureRevision) return;
      if (error) throw error;
      processedCutoutUrl = new URL(data.prediction.cutout_url,api).href;
      await window.EcoSegmentation.open(activeGarmentId, data);
      if (revision !== captureRevision) return;
      showPreprocessedResultView();
      resultGarmentIdText.textContent = `Saved locally • ${activeGarmentId.slice(0,8)}`;
    } catch (err) {
      if (revision !== captureRevision) return;
      pendingSegmentation = null;
      if (aiLoadingModal) aiLoadingModal.style.display='none';
      processedCutoutUrl = null;
      uploadStateCard.style.display='block';
      stateReady.style.display=stateUploading.style.display=stateSuccess.style.display='none';
      stateFailure.style.display='block';
      failureReasonText.textContent=err.message || 'Local processing failed. Please retry.';
    } finally {
      if (revision === captureRevision) pipelineRunning = false;
    }
  }

  // Display the Preprocessed Result (Sized perfectly to fit the screen)
  function showPreprocessedResultView() {
    document.getElementById('capture-title').textContent = 'Confirm garment';
    if (aiLoadingModal) aiLoadingModal.style.display = 'none';

    // Optimize screen-content container for result view (removes 96px bottom buffer)
    const captureContent = document.querySelector('#capture-screen .screen-content');
    if (captureContent) {
      captureContent.classList.add('result-view-active');
      captureContent.scrollTop = 0;
    }

    // Hide viewfinder, tip banner & actions bar to guarantee zero scrolling needed
    if (viewfinder) viewfinder.style.display = 'none';
    if (uploadStateCard) uploadStateCard.style.display = 'none';
    if (captureActionsBar) captureActionsBar.style.display = 'none';

    if (preprocessedResultView) {
      preprocessedResultView.style.display = 'block';

      if (cutoutDisplayImg) {
        cutoutDisplayImg.src = processedCutoutUrl;
        cutoutCanvasContainer.classList.remove('show-original');
      }

      if (btnShowCutout && btnShowOriginal) {
        btnShowCutout.classList.add('active');
        btnShowOriginal.classList.remove('active');
      }

      if (resultGarmentIdText) {
        resultGarmentIdText.textContent = `#${activeGarmentId}`;
      }

      if (resultScaleStatus) {
        resultScaleStatus.textContent = 'Template estimate';
      }
    }
  }

  // Toggle Cutout vs Original
  if (btnShowCutout) {
    btnShowCutout.addEventListener('click', () => {
      btnShowCutout.classList.add('active');
      btnShowOriginal.classList.remove('active');
      if (cutoutDisplayImg) cutoutDisplayImg.src = processedCutoutUrl;
      if (cutoutCanvasContainer) cutoutCanvasContainer.classList.remove('show-original');
    });
  }

  if (btnShowOriginal) {
    btnShowOriginal.addEventListener('click', () => {
      btnShowOriginal.classList.add('active');
      btnShowCutout.classList.remove('active');
      if (cutoutDisplayImg) cutoutDisplayImg.src = originalCapturedUrl;
      if (cutoutCanvasContainer) cutoutCanvasContainer.classList.add('show-original');
    });
  }

  // New Photo / Retake from result


  document.addEventListener('eco:segmentation-continue', () => {
    if (activeGarmentId && captureScreen.classList.contains('active-screen')) { hideAllScreens(); document.getElementById('measurements-screen').classList.add('active-screen'); window.EcoMeasurements.open(activeGarmentId); }
  });
  document.addEventListener('eco:measurements-confirmed',event=>{if(activeGarmentId===event.detail.garmentId&&document.getElementById('measurements-screen').classList.contains('active-screen')){selectedSizeLabel=event.detail.sizeLabel||selectedSizeLabel;hideAllScreens();document.getElementById('damage-screen').classList.add('active-screen');window.EcoDamage.open(activeGarmentId);}});
  document.addEventListener('eco:damage-confirmed',()=>{if(activeGarmentId&&document.getElementById('damage-screen').classList.contains('active-screen')&&window.EcoDamage.isConfirmed(activeGarmentId)){hideAllScreens();document.getElementById('fabric-screen').classList.add('active-screen');window.EcoFabric.open(activeGarmentId);}});
  document.addEventListener('eco:fabric-confirmed',showPanelsScreen);
  document.getElementById('fabric-back').addEventListener('click',()=>{hideAllScreens();document.getElementById('damage-screen').classList.add('active-screen');window.EcoDamage.open(activeGarmentId);});
  document.getElementById('damage-back').addEventListener('click',()=>{hideAllScreens();document.getElementById('measurements-screen').classList.add('active-screen');window.EcoMeasurements.open(activeGarmentId);});
  document.getElementById('measurements-back').addEventListener('click', showCaptureScreen);

  function resetCaptureScreen() {
    document.getElementById('resume-project-loading').hidden = true;
    document.getElementById('capture-title').textContent = 'Upload garment';
    document.getElementById('saved-upload').hidden = true;
    window.EcoSegmentation?.clear();
    ++captureRevision;
    captureRequest?.abort();
    captureRequest = null;
    pendingSegmentation = null;
    pipelineRunning = false;
    if (aiLoadingModal) aiLoadingModal.style.display = 'none';
    stopCameraStream();
    cutoutDisplayImg.removeAttribute('src');
    previewImg.style.display = 'none';
    previewImg.src = '';
    diagonalBg.style.display = 'block';
    btnRetake.style.display = 'none';

    if (viewfinder) viewfinder.style.display = 'block';
    if (preprocessedResultView) preprocessedResultView.style.display = 'none';
    if (uploadStateCard) uploadStateCard.style.display = 'none';
    if (captureActionsBar) captureActionsBar.style.display = 'flex';

    const captureContent = document.querySelector('#capture-screen .screen-content');
    if (captureContent) {
      captureContent.classList.remove('result-view-active');
    }

    currentCapturedData = null;
    activeGarmentId = null;
    processedCutoutUrl = null;
    originalCapturedUrl = null;

    if (btnTakePhoto) {
      btnTakePhoto.querySelector('span').textContent = 'Take photo';
    }
    if (filePickerInput) {
      filePickerInput.value = '';
    }
  }

  for (const button of [btnRetake, document.getElementById('replace-saved-photo')]) {
    button?.addEventListener('click', resetCaptureScreen);
  }

  // Demo generator for instant sample garment
  function createMockCapture(name, size) {
    const canvas = document.createElement('canvas');
    canvas.width = 600;
    canvas.height = 450;
    const ctx = canvas.getContext('2d');

    // Denim fabric backdrop
    ctx.fillStyle = '#1C3144';
    ctx.fillRect(0, 0, 600, 450);

    // Diagonal twill weave
    ctx.strokeStyle = '#27425B';
    ctx.lineWidth = 1.5;
    for (let i = -450; i < 600; i += 16) {
      ctx.beginPath();
      ctx.moveTo(i, 0);
      ctx.lineTo(i + 450, 450);
      ctx.stroke();
    }

    // Folded denim garment shape
    ctx.fillStyle = '#162737';
    ctx.beginPath();
    ctx.roundRect(70, 60, 460, 330, 20);
    ctx.fill();

    // Fabric cutting stitch lines in neon lime
    ctx.strokeStyle = '#CCFF00';
    ctx.lineWidth = 2;
    ctx.setLineDash([8, 6]);
    ctx.stroke();
    ctx.setLineDash([]);

    const mockDataUrl = canvas.toDataURL('image/jpeg');
    displayCapturedImage(mockDataUrl, name, size);
  }

  if (ctrlSampleDemo) {
    ctrlSampleDemo.addEventListener('click', () => {
      showCaptureScreen();
      createMockCapture('vintage_denim_jacket.jpg', '3.1 MB');
    });
  }

  // ==============================================================
  // SCREEN 5: PANELS FLOW ENGINE
  // ==============================================================
  const panelsScreen = document.getElementById('panels-screen');
  const btnPanelsBack = document.getElementById('btn-panels-back');
  const panelsGarmentSubtitle = document.getElementById('panels-garment-subtitle');
  const unitCmBtn = document.getElementById('unit-cm-btn');
  const unitInBtn = document.getElementById('unit-in-btn');
  const toggleDiagramBtn = document.getElementById('toggle-diagram-btn');
  const toggleMockupBtn = document.getElementById('toggle-mockup-btn');
  const panelsDiagramContainer = document.getElementById('panels-diagram-container');
  const panelsMockupContainer = document.getElementById('panels-mockup-container');
  const mockupShimmer = document.getElementById('mockup-shimmer');
  const mockupImageWrap = document.getElementById('mockup-image-wrap');
  const panelsMockupImg = document.getElementById('panels-mockup-img');
  const mockupFallbackNotice = document.getElementById('mockup-fallback-notice');
  const panelsCanvas = document.getElementById('panels-canvas');
  const panelsListItems = document.getElementById('panels-list-items');
  const panelsCount = document.getElementById('panels-count');
  const btnExportPdf = document.getElementById('btn-export-pdf');

  let useInches = window.EcoAuth?.user?.preferences?.units==='in';
  if(useInches){unitInBtn?.classList.add('active');unitCmBtn?.classList.remove('active');}
  let activeMockupTab = false;
  let currentPanelsData = [];
  let currentPhotoRegions = [];

  async function showPanelsScreen() {
    const id = activeGarmentId;
    if (!id || !document.getElementById('fabric-screen').classList.contains('active-screen') || !window.EcoFabric?.isConfirmed(id)) return;
    const locallyConfirmed = [window.EcoSegmentation,window.EcoMeasurements,window.EcoDamage,window.EcoFabric]
      .every(review => review?.isConfirmed(id));
    if (!locallyConfirmed) {
      try {
        const saved = await window.EcoSegmentation.request(`/local/garments/${id}`);
        if (activeGarmentId !== id || !document.getElementById('fabric-screen').classList.contains('active-screen')) return;
        if (![saved.segmentation_confirmation_id,saved.measurement_confirmation_id,saved.damage_confirmation_id,saved.fabric_confirmation_id].every(Boolean)) return;
      } catch (_) { return; }
    }
    useInches=window.EcoAuth?.user?.preferences?.units==='in';
    unitInBtn?.classList.toggle('active',useInches);unitCmBtn?.classList.toggle('active',!useInches);
    hideAllScreens();
    if (panelsScreen) panelsScreen.classList.add('active-screen');
    loadAndRenderPanels();
  }

  if (btnPanelsBack) {
    btnPanelsBack.addEventListener('click', () => {
      if (currentCapturedData) showCaptureScreen();
      else showHomeScreen();
    });
  }

  document.addEventListener('eco:preferences-changed',event=>(event.detail.units==='in'?unitInBtn:unitCmBtn)?.click());

  // Unit Toggles
  if (unitCmBtn && unitInBtn) {
    unitCmBtn.addEventListener('click', () => {
      useInches = false;
      unitCmBtn.classList.add('active');
      unitInBtn.classList.remove('active');
      drawPanelsDiagram(currentPanelsData);
      renderPanelBreakdown();
    });

    unitInBtn.addEventListener('click', () => {
      useInches = true;
      unitInBtn.classList.add('active');
      unitCmBtn.classList.remove('active');
      drawPanelsDiagram(currentPanelsData);
      renderPanelBreakdown();
    });
  }

  // Diagram vs AI Mockup Toggle
  if (toggleDiagramBtn && toggleMockupBtn) {
    toggleDiagramBtn.addEventListener('click', () => {
      activeMockupTab = false;
      toggleDiagramBtn.classList.add('active');
      toggleMockupBtn.classList.remove('active');
      panelsDiagramContainer.style.display = 'block';
      panelsMockupContainer.style.display = 'none';
      unitCmBtn.disabled=unitInBtn.disabled=false;
      renderPanelBreakdown();
    });

    toggleMockupBtn.addEventListener('click', () => {
      activeMockupTab = true;
      toggleMockupBtn.classList.add('active');
      toggleDiagramBtn.classList.remove('active');
      panelsDiagramContainer.style.display = 'none';
      panelsMockupContainer.style.display = 'block';
      unitCmBtn.disabled=unitInBtn.disabled=true;
      renderPanelBreakdown();
      triggerAIMockupFlow();
    });
  }

  let panelsRequestVersion = 0;
  document.addEventListener('eco:panels-confirmed', event => {currentCanonicalPanels=event.detail.panels;});
  let currentCanonicalPanels = [];
  const panelStatus = document.createElement('div');
  panelStatus.className = 'panel-area-summary';
  panelStatus.setAttribute('role', 'status');
  panelsDiagramContainer.before(panelStatus);
  const retryPanels = document.createElement('button');
  retryPanels.type = 'button'; retryPanels.textContent = 'Retry panel generation';
  retryPanels.className = 'secondary-pill-btn'; retryPanels.hidden = true;
  retryPanels.addEventListener('click', loadAndRenderPanels);
  panelStatus.after(retryPanels);

  async function loadAndRenderPanels() {
    const requestVersion = ++panelsRequestVersion;
    const garmentId = activeGarmentId;
    if (garmentId) window.EcoPanels?.prepare(garmentId);
    const typeKey = selectedGarmentType || 't_shirt';
    const size = selectedSizeLabel || 'M';
    currentPanelsData = []; currentCanonicalPanels = []; currentPhotoRegions = [];
    highlightedPanel = null;
    activeMockupTab = false;
    toggleDiagramBtn.click();
    panelsMockupImg.removeAttribute('src');
    mockupImageWrap.style.display = 'none';
    document.getElementById('btn-find-products').disabled = true;
    btnExportPdf.disabled = true; toggleMockupBtn.disabled = true; retryPanels.hidden = true;
    panelStatus.textContent = 'Generating garment panels…';
    panelsCount.textContent = '0';
    renderPanelsList([]); drawPanelsDiagram([]);
    panelsGarmentSubtitle.textContent = `${GARMENT_LABELS[typeKey] || typeKey} • Size ${size}`;
    try {
      const res = await fetch(api+'/generate-panels', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({garment_id: garmentId || null, garment_type: typeKey, size_label: size}),
        signal: AbortSignal.timeout(15000)
      });
      if (!res.ok) throw new Error(`Panel service returned ${res.status}`);
      const data = await res.json();
      if (requestVersion !== panelsRequestVersion || garmentId !== activeGarmentId) return;
      if (!data.computed_panels?.length) throw new Error('No panel geometry returned');
      currentCanonicalPanels = data.computed_panels;
      currentPanelsData = currentCanonicalPanels.map(p => ({...p,
        w_cm:p.dimensions_cm.width,h_cm:p.dimensions_cm.height,
        top_w:p.dimensions_cm.top_width,bot_w:p.dimensions_cm.bottom_width,
        rx:p.normalized_rect.x,ry:p.normalized_rect.y,rw:p.normalized_rect.w,rh:p.normalized_rect.h
      }));
      panelsCount.textContent = currentPanelsData.length;
      const area = data.area_summary;
      panelStatus.textContent = `Estimated panel area: ${area.total_panel_area_cm2.toLocaleString()} cm² (${area.total_panel_area_m2.toFixed(3)} m²). ${area.note} Basis: ${area.measurement_basis.replaceAll("_", " ")}.`;
      if (['failed','unavailable'].includes(data.persistence_status)) panelStatus.textContent += ' Local database save failed; please retry before closing the app.';
      drawPanelsDiagram(currentPanelsData); renderPanelBreakdown();
      if (garmentId && window.EcoPanels) {
        document.getElementById('hybrid-panel-actions').append(panelsScreen.querySelector('.panels-bottom-bar'));
        await window.EcoPanels.open(garmentId);
      } else {
        document.getElementById('btn-find-products').disabled = false;
        btnExportPdf.disabled = false;
      }
      toggleMockupBtn.disabled = false;
    } catch (error) {
      if (requestVersion !== panelsRequestVersion || garmentId !== activeGarmentId) return;
      panelStatus.textContent = 'Could not generate panels. Check the backend connection and retry.';
      retryPanels.hidden = false;
    }
  }

  let highlightedPanel = null;
  function drawPanelsDiagram(panels) {
    if (!panelsCanvas) return;
    const ctx = panelsCanvas.getContext('2d');
    const w = panelsCanvas.width;
    const h = panelsCanvas.height;

    ctx.clearRect(0, 0, w, h);

    ctx.fillStyle = '#F0F1F4';
    ctx.fillRect(0, 0, w, h);

    // Drawing area bounds with margin
    const pad = 16;
    const drawW = w - (pad * 2);
    const drawH = h - (pad * 2);

    // 2. Render each Non-Overlapping Pattern Piece
    panels.forEach((p, idx) => {
      const px = pad + p.rx * drawW;
      const py = pad + p.ry * drawH;
      const pw = p.rw * drawW;
      const ph = p.rh * drawH;

      ctx.save();
      ctx.beginPath();

      if (p.outline?.length) {
        p.outline.forEach(([x,y],i) => i ? ctx.lineTo(px+x*pw,py+y*ph) : ctx.moveTo(px+x*pw,py+y*ph));
        ctx.closePath();
      } else if (p.name.includes('Leg')) {
        ctx.moveTo(px + pw*.14,py);ctx.lineTo(px + pw*.8,py);
        ctx.quadraticCurveTo(px + pw*.78,py + ph*.18,px + pw,py + ph*.24);
        ctx.lineTo(px + pw*.87,py + ph);ctx.lineTo(px,py + ph);ctx.closePath();
      } else if (p.shape === 'curved_neckline') {
        const neckY = py + ph * 0.16;
        const scoopY = py + ph * 0.32;
        ctx.moveTo(px, neckY);
        ctx.lineTo(px + pw * 0.30, neckY);
        ctx.quadraticCurveTo(px + pw / 2, scoopY, px + pw * 0.70, neckY);
        ctx.lineTo(px + pw, neckY);
        ctx.lineTo(px + pw, py + ph);
        ctx.lineTo(px, py + ph);
        ctx.closePath();
      } else if (p.shape === 'trapezoid') {
        const inset = pw * 0.12;
        ctx.moveTo(px + inset, py);
        ctx.lineTo(px + pw - inset, py);
        ctx.lineTo(px + pw, py + ph);
        ctx.lineTo(px, py + ph);
        ctx.closePath();
      } else {
        // Rectangle / Neckband / Back bodice
        ctx.rect(px, py, pw, ph);
      }

      // Keep the current silhouette as the clip for a subtle woven-fabric fill.
      ctx.fillStyle = '#34536E'; ctx.fill();
      ctx.save();ctx.clip();ctx.strokeStyle='rgba(255,255,255,.14)';ctx.lineWidth=.6;
      for(let x=px-ph;x<px+pw;x+=3){ctx.beginPath();ctx.moveTo(x,py+ph);ctx.lineTo(x+ph,py);ctx.stroke();}
      ctx.restore();
      ctx.strokeStyle=highlightedPanel === p.id ? '#A5D600' : '#21394D';ctx.lineWidth=highlightedPanel === p.id ? 3 : 1.5;ctx.stroke();
      ctx.save();ctx.translate(px+pw/2,py+ph/2);ctx.scale(Math.max(.5,(pw-8)/pw),Math.max(.5,(ph-8)/ph));ctx.translate(-px-pw/2,-py-ph/2);
      ctx.setLineDash([3,2]);ctx.strokeStyle='#DCE5EC';ctx.lineWidth=1;ctx.stroke();ctx.restore();
      ctx.restore();

      const cx = px + pw/2, cy = py + ph/2;
      ctx.fillStyle='#fff';ctx.font='bold 12px Manrope, sans-serif';
      ctx.textAlign='center';ctx.textBaseline='middle';ctx.fillText(p.id,cx,cy);

      // 5. Dimension Label (Placed cleanly at bottom, avoiding any overlap)
      const valW = useInches ? (p.w_cm / 2.54).toFixed(1) + ' in' : p.w_cm.toFixed(1) + ' cm';
      ctx.fillStyle = '#45524A';
      ctx.font = 'bold 9.5px Manrope, sans-serif';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'bottom';
      ctx.fillText(valW, cx, py - 7);
    });
  }

  function renderPanelBreakdown() {
    const title=document.getElementById('panels-list-title');
    const hint=panelsScreen.querySelector('.breakdown-hint');
    if(!activeMockupTab){
      title.textContent='Source panels';hint.textContent='Tap to highlight';panelsCount.textContent=currentPanelsData.length;renderPanelsList(currentPanelsData);return;
    }
    title.textContent='Visible photo pieces';hint.textContent='Photographed side only';panelsCount.textContent=currentPhotoRegions.length;
    panelsListItems.replaceChildren();
    for(const region of currentPhotoRegions){
      const row=document.createElement('div');row.className='panel-row-item photo-piece-row';
      const badge=document.createElement('div');badge.className='panel-badge-circle';badge.textContent=region.id;
      const info=document.createElement('div');info.className='panel-info-col';
      const name=document.createElement('div');name.className='panel-title';name.textContent=region.name;
      const note=document.createElement('div');note.className='panel-sub';note.textContent='Actual pixels from your upload';info.append(name,note);row.append(badge,info);panelsListItems.append(row);
    }
  }

  function renderPanelsList(panels) {
    if (!panelsListItems) return;
    panelsListItems.innerHTML = '';
    panels.forEach(p => {
      const dimStr = useInches ? `${(p.w_cm / 2.54).toFixed(1)} × ${(p.h_cm / 2.54).toFixed(1)} in` : `${p.w_cm.toFixed(1)} × ${p.h_cm.toFixed(1)} cm`;
      const item = document.createElement('div');
      item.className = 'panel-row-item';
      item.tabIndex = 0;
      item.setAttribute('role', 'button');
      item.setAttribute('aria-pressed', String(highlightedPanel === p.id));
      const selectPiece = () => { highlightedPanel = highlightedPanel === p.id ? null : p.id; drawPanelsDiagram(panels); renderPanelsList(panels); };
      item.addEventListener('click', selectPiece);
      item.addEventListener('keydown', event => { if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); selectPiece(); } });
      const escape = value => String(value).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
      item.innerHTML = `
        <div class="panel-badge-circle">${p.id}</div>
        <div class="panel-info-col">
          <div class="panel-title">${escape(p.name)}</div>
          <div class="panel-sub">${p.area_cm2.toLocaleString()} cm² × ${p.quantity || 1} · ${escape(p.notes)}</div>
        </div>
        <div class="panel-dim-tag">${dimStr}</div>
      `;
      panelsListItems.appendChild(item);
    });
  }

  // Trigger AI Mockup: Uses Gemini API & Split-Panel Deconstruction Engine
  let photoPreviewRequest = 0;
  const photoCutControls = document.getElementById('photo-cut-controls');

  function renderPhotoCutControls(settings) {
    photoCutControls.replaceChildren();
    const heading = document.createElement('strong'); heading.textContent='Adjust the photo cuts'; photoCutControls.append(heading);
    const note = document.createElement('p'); note.textContent='These are suggested cut positions, not detected sewing seams.'; photoCutControls.append(note);
    const fullSize=document.createElement('a');fullSize.href=panelsMockupImg.src;fullSize.target='_blank';fullSize.rel='noopener';fullSize.textContent='Open full-size photo panels ↗';photoCutControls.append(fullSize);
    const fields = selectedGarmentType === 'jeans' || selectedGarmentType === 'pants'
      ? [['waistband_split','Waist section',5,25],['leg_split','Leg separation',25,75]]
      : [['body_left','Left body edge',2,44],['body_right','Right body edge',56,98],...(selectedGarmentType === 'maxi_dress' ? [['waist_split','Waist cut',20,70]] : [])];
    for (const [name,title,min,max] of fields) {
      const label=document.createElement('label'); label.textContent=title;
      const input=document.createElement('input');input.type='range';input.min=min;input.max=max;input.step=1;input.name=name;input.value=Math.round(settings[name]*100);input.setAttribute('aria-label',title);
      const value=document.createElement('output');value.textContent=input.value+'%';input.addEventListener('input',()=>value.textContent=input.value+'%');
      label.append(input,value);photoCutControls.append(label);
    }
    const actions=document.createElement('div');actions.className='photo-cut-actions';
    const update=document.createElement('button');update.type='button';update.textContent='Update photo panels';
    update.addEventListener('click',()=>{const cuts={...settings};photoCutControls.querySelectorAll('input').forEach(input=>cuts[input.name]=Number(input.value)/100);triggerAIMockupFlow(cuts);});
    const reset=document.createElement('button');reset.type='button';reset.textContent='Reset suggested cuts';reset.addEventListener('click',()=>triggerAIMockupFlow({}));
    actions.append(update,reset);photoCutControls.append(actions);photoCutControls.hidden=false;
  }

  async function triggerAIMockupFlow(photoCuts) {
    const requestVersion = panelsRequestVersion;
    const previewRequest = ++photoPreviewRequest;
    mockupShimmer.style.display='flex';mockupImageWrap.style.display='none';mockupFallbackNotice.style.display='none';photoCutControls.hidden=true;
    const sourceImage=processedCutoutUrl || originalCapturedUrl;
    if (!sourceImage) { mockupShimmer.style.display='none';mockupFallbackNotice.style.display='block';return; }
    try {
      const response=await fetch(api+'/garments/generate-ai-mockup',{
        method:'POST',headers:{'Content-Type':'application/json'},signal:AbortSignal.timeout(40000),
        body:JSON.stringify({garment_id:activeGarmentId,image_data:activeGarmentId?undefined:sourceImage,
          garment_type:selectedGarmentType||'t_shirt',size_label:selectedSizeLabel||'M',photo_cuts:photoCuts})
      });
      const data=await response.json();
      if(!response.ok||data.status!=='ready')throw new Error(data.detail || data.message || 'Could not create the photo panels. Please retry.');
      if(requestVersion!==panelsRequestVersion||previewRequest!==photoPreviewRequest)return;
      currentPhotoRegions=data.visible_regions||[];
      renderPanelBreakdown();
      panelsMockupImg.src=data.mockup_data_url || new URL(data.mockup_url,api).href;
      mockupShimmer.style.display='none';mockupImageWrap.style.display='block';
      if(data.photo_cuts && Object.keys(data.photo_cuts).length)renderPhotoCutControls(data.photo_cuts);
    }catch(error){
      if(requestVersion!==panelsRequestVersion||previewRequest!==photoPreviewRequest)return;
      mockupShimmer.style.display='none';mockupFallbackNotice.style.display='block';mockupFallbackNotice.textContent=error.message;
    }
  }

  // Client-side jsPDF fallback generator for 2-page tech-pack
  // Export 2-Page Tailoring PDF (Triggered on #btn-export-pdf)
  async function exportTailoringPdf() {
    if (!btnExportPdf || !currentCanonicalPanels.length) return;
    const origHtml = btnExportPdf.innerHTML;

    try {
      btnExportPdf.disabled = true;
      btnExportPdf.innerHTML = `
        <span class="btn-spinner" style="display:inline-block;width:14px;height:14px;border:2px solid rgba(0,0,0,0.2);border-top-color:#000;border-radius:50%;animation:spin 0.8s linear infinite;margin-right:8px;vertical-align:middle;"></span>
        <span>Building 2-Page PDF...</span>
      `;

      // 1. Get CAD Diagram Canvas DataURL
      const cadCanvas = document.getElementById('panels-canvas');
      const cadDataUrl = cadCanvas ? cadCanvas.toDataURL('image/png') : null;

      // 2. Get AI Mockup DataURL
      let mockupDataUrl = null;
      if (panelsMockupImg && panelsMockupImg.src && panelsMockupImg.src.startsWith('data:')) {
        mockupDataUrl = panelsMockupImg.src;
      }

      // 3. Request 2-Page PDF from Backend API
      let pdfBlob = null;
      try {
        const res = await fetch(api+'/garments/export-pdf', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            garment_id: activeGarmentId || 'GMT-CUSTOM',
            garment_type: selectedGarmentType || 't_shirt',
            size_label: selectedSizeLabel || 'M',
            panels: currentCanonicalPanels,
            cad_diagram_data_url: cadDataUrl,
            mockup_data_url: mockupDataUrl,
          })
        });
        if (res.ok) {
          pdfBlob = await res.blob();
        }
      } catch (e) {
        console.warn('[PDF Export] Backend export failed:', e);
      }

      // 4. Client-side fallback if backend unavailable
      if (!pdfBlob) {
        throw new Error('PDF service unavailable. Please retry once the backend is connected.');
      }

      if (pdfBlob) {
        const downloadUrl = URL.createObjectURL(pdfBlob);
        const a = document.createElement('a');
        a.href = downloadUrl;
        a.download = `EcoStitch_Pattern_${activeGarmentId || 'CAD'}.pdf`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        setTimeout(() => URL.revokeObjectURL(downloadUrl), 5000);
      } else {
        alert('Could not generate PDF. Please ensure backend server is active.');
      }
    } catch (err) {
      console.error('[PDF Export Error]:', err);
      alert('Error downloading PDF: ' + err.message);
    } finally {
      btnExportPdf.disabled = false;
      btnExportPdf.innerHTML = origHtml;
    }
  }

  if (btnExportPdf) {
    btnExportPdf.addEventListener('click', () => {
      exportTailoringPdf();
    });
  }
  window.EcoWorkflowProject = {
    id: () => activeGarmentId,
    open(stage, project) {
      const id = activeGarmentId;
      if (!id || id !== project.id) return;
      if (stage < 2) {
        showCaptureScreen();
        if (stage === 0) {
          document.getElementById('saved-upload-image').src = originalCapturedUrl;
          document.getElementById('saved-upload').hidden = false;
        } else {
          showPreprocessedResultView();
          return window.EcoSegmentation.open(id);
        }
        return;
      }

      const reviews = [
        ['measurements-screen', window.EcoMeasurements], ['damage-screen', window.EcoDamage],
        ['fabric-screen', window.EcoFabric], ['panels-screen', window.EcoPanels]
      ];
      const review = reviews[stage - 2];
      if (review) {
        const [screenId, module] = review;
        hideAllScreens();
        const target = document.getElementById(screenId);
        target.classList.add('active-screen');
        target.querySelector('.screen-content').scrollTop = 0;
        if (stage === 5) {
          currentCanonicalPanels = project.computed_panels || [];
          panelsGarmentSubtitle.textContent = GARMENT_LABELS[project.garment_type] || 'Garment';
          document.getElementById('hybrid-panel-actions').append(panelsScreen.querySelector('.panels-bottom-bar'));
        }
        if (stage === 5 && !project.panel_prediction_id) return loadAndRenderPanels();
        return module.open(id);
      }
      return window.EcoRecommendations.open({garmentId:id,destination:stage===8?'finish':stage===7?'preview':null,
        historical:stage===8&&project.workflowHistorical?project:null});
    }
  };

  async function openSavedProject(project, requestedStage) {
    setWorkspaceMenu(false);
    resetCaptureScreen();
    activeGarmentId = project.id;
    selectedGarmentType = project.garment_type;
    selectedSizeLabel = project.size_label;
    originalCapturedUrl = new URL('/local/files/' + project.image_url, api).href;
    processedCutoutUrl = project.cutout_image_url ? new URL('/local/files/' + project.cutout_image_url, api).href : null;
    const loader=document.getElementById('resume-project-loading');
    const revision=captureRevision;
    document.getElementById('project-resume-error').textContent='';
    loader.hidden=false;
    try {
      const position=await window.EcoWorkflowResume(project);
      if(revision!==captureRevision)return;
      const stage=Number.isInteger(requestedStage)&&requestedStage>=0
        ?Math.min(requestedStage,position.stage):position.stage;
      await window.EcoWorkflowProject.open(stage,position.project);
      await new Promise(resolve=>setTimeout(resolve,300));
    } catch (error) {
      if(revision===captureRevision){
        showHomeScreen(showAllProjects);
        document.getElementById('project-resume-error').textContent=error.message;
      }
    } finally {
      if(revision===captureRevision)loader.hidden=true;
    }
  }

  function projectRow(project) {
    const row = document.createElement('li');
    const thumbnail = document.createElement('div');
    thumbnail.className = 'workspace-thumbnail';
    if (project.image_url) {
      const image = document.createElement('img');
      image.alt = '';
      image.loading = 'lazy';
      image.src = new URL('/local/files/' + project.image_url, api).href;
      image.addEventListener('error', () => image.remove(), { once: true });
      thumbnail.append(image);
    }
    const info = document.createElement('div');
    const name = document.createElement('strong');
    const garment = GARMENT_LABELS[project.garment_type] || project.garment_type || 'Garment';
    name.textContent = project.project_name || (project.size_label ? garment + ' · ' + project.size_label : garment);
    const status = document.createElement('small');
    const complete = project.status === 'upcycled';
    status.textContent = complete ? 'Completed' : project.status === 'uploaded' ? 'Saved' : 'In progress';
    info.append(name, status);
    const action = document.createElement('button');
    action.type = 'button';
    action.textContent = complete ? 'View' : 'Continue';
    action.setAttribute('aria-label', action.textContent + ' ' + name.textContent);
    action.addEventListener('click', () => openSavedProject(project));
    row.append(thumbnail, info, action);
    return row;
  }

  async function loadLocalProjects() {
    const version = ++projectLoadVersion;
    const list = document.getElementById('dashboard-projects');
    const message = document.getElementById('dashboard-project-message');
    if (!list.children.length) message.textContent = 'Loading projects…';
    try {
      const response = await fetch(api + '/local/garments', { signal: AbortSignal.timeout(10000) });
      if (!response.ok) throw new Error('Could not load projects.');
      const projects = await response.json();
      if (version !== projectLoadVersion) return;
      document.getElementById('dashboard-saved').textContent = projects.length.toLocaleString();
      message.textContent = projects.length ? '' : 'No saved projects yet.';
      list.replaceChildren(...(showAllProjects ? projects : projects.slice(0, 4)).map(projectRow));
    } catch {
      if (version !== projectLoadVersion) return;
      const retry = document.createElement('button');
      retry.type = 'button';
      retry.textContent = 'Retry';
      retry.addEventListener('click', loadLocalProjects);
      message.replaceChildren('Could not load projects. ', retry);
    }
  }
  loadLocalProjects();

  document.getElementById('btn-find-products').addEventListener('click',()=>{
    if(activeGarmentId&&currentCanonicalPanels.length)document.dispatchEvent(new CustomEvent('eco:show-recommendations',{detail:{garmentId:activeGarmentId}}));
  });
  document.addEventListener('eco:impact-changed',loadLocalProjects);
  document.addEventListener('eco:segmentation-changed', event => {
    const value=event.detail;
    if(value.garment_id!==activeGarmentId)return;
    selectedGarmentType=value.garment_type;
    const result=value.confirmed||value.prediction;
    if(result){processedCutoutUrl=new URL(result.cutout_url,api).href;cutoutDisplayImg.src=processedCutoutUrl;}
  });
  document.addEventListener('eco:marketplace-close',showHomeScreen);
  document.addEventListener('eco:marketplace-open', () => { stopCameraStream(); selectWorkspacePage('gallery'); });

  const locationKey=`ecostitch-workspace:${detail.user.id}`;
  const workflowScreens=['capture-screen','capture-screen','measurements-screen','damage-screen','fabric-screen',
    'panels-screen','recommendations-screen','product-preview-screen','project-finish-screen'];
  const workspaceTabs={'green-screen':'green','marketplace-screen':'gallery','tryon-screen':'try-on'};
  const resumeLoader=document.getElementById('resume-project-loading');
  const viewport=resumeLoader.parentElement;
  let restoringLocation=true;
  function rememberLocation(){
    if(restoringLocation||!resumeLoader.hidden)return;
    const screen=viewport.querySelector('.screen.active-screen')?.id;
    if(!screen)return;
    let locationState={tab:workspaceTabs[screen]||(showAllProjects?'projects':'home')};
    const stage=workflowScreens.indexOf(screen);
    if(stage>=0){
      locationState={tab:'upcycling',projectId:activeGarmentId,stage:stage===0
        && document.getElementById('capture-title').textContent==='Confirm garment'
        && document.getElementById('saved-upload').hidden?1:stage};
    }
    try{sessionStorage.setItem(locationKey,JSON.stringify(locationState));}catch(_){}
  }
  const locationObserver=new MutationObserver(rememberLocation);
  viewport.querySelectorAll('.screen').forEach(screen=>locationObserver.observe(screen,{attributes:true,attributeFilter:['class']}));
  [resumeLoader,document.getElementById('saved-upload')].forEach(element=>locationObserver.observe(element,{attributes:true,attributeFilter:['hidden']}));
  locationObserver.observe(document.getElementById('capture-title'),{childList:true,subtree:true,characterData:true});
  window.addEventListener('pagehide',rememberLocation);
  queueMicrotask(async()=>{
    try{
      const previous=JSON.parse(sessionStorage.getItem(locationKey)||'null');
      if(previous?.tab==='upcycling'){
        if(!previous.projectId)beginNewProject();
        else{
          const revision=captureRevision;
          resumeLoader.hidden=false;
          const project=await window.EcoSegmentation.request(`/local/garments/${encodeURIComponent(previous.projectId)}`);
          if(revision===captureRevision&&homeScreen.classList.contains('active-screen'))await openSavedProject(project,previous.stage);
        }
      }else if(['projects','green','gallery','try-on'].includes(previous?.tab)){
        workspaceNavigation.querySelector(`[data-tab="${previous.tab}"]`)?.click();
      }
    }catch(_){}
    finally{resumeLoader.hidden=true;restoringLocation=false;rememberLocation();}
  });

});
