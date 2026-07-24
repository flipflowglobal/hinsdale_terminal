document.addEventListener('DOMContentLoaded', () => {
  // Elements
  const statusBadge = document.getElementById('statusBadge');
  const statusText = document.getElementById('statusText');
  const toggleBotBtn = document.getElementById('toggleBotBtn');
  const scanBtn = document.getElementById('scanBtn');
  const terminalOutput = document.getElementById('terminalOutput');
  const clearLogsBtn = document.getElementById('clearLogsBtn');
  const logSearchInput = document.getElementById('logSearchInput');
  const saveConfigBtn = document.getElementById('saveConfigBtn');

  // Metrics
  const metricMaxPosition = document.getElementById('metricMaxPosition');
  const metricGasBudget = document.getElementById('metricGasBudget');
  const metricMinProfit = document.getElementById('metricMinProfit');
  const metricActiveChain = document.getElementById('metricActiveChain');
  const metricChainId = document.getElementById('metricChainId');

  // Config Form
  const inputMaxPosition = document.getElementById('inputMaxPosition');
  const inputGasBudget = document.getElementById('inputGasBudget');
  const inputMinProfit = document.getElementById('inputMinProfit');
  const inputScanInterval = document.getElementById('inputScanInterval');
  const selectActiveChain = document.getElementById('selectActiveChain');
  const selectDryRun = document.getElementById('selectDryRun');

  let isRunning = false;

  // Initialize
  loadConfig();
  checkBotStatus();

  // Tab Switching
  document.querySelectorAll('.tab-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
      document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));

      btn.classList.add('active');
      const tabId = btn.getAttribute('data-tab');
      document.getElementById(tabId).classList.add('active');
    });
  });

  // Toggle Bot
  toggleBotBtn.addEventListener('click', async () => {
    if (isRunning) {
      appendLog('system', 'Requesting bot termination...');
      const res = await window.electronAPI.stopBot();
      if (res.success) {
        updateBotStatusUI(false);
      }
    } else {
      appendLog('system', 'Starting Hinsdale Terminal bot...');
      const res = await window.electronAPI.startBot();
      if (res.success) {
        updateBotStatusUI(true);
      } else {
        appendLog('error', `Failed to start: ${res.error}`);
      }
    }
  });

  // Run One-Shot Scan
  scanBtn.addEventListener('click', async () => {
    appendLog('system', 'Triggering one-shot arbitrage scan across active DEX routes...');
    scanBtn.disabled = true;
    scanBtn.innerText = 'Scanning...';
    try {
      const res = await window.electronAPI.runScan();
      if (res.success) {
        appendLog('stdout', res.output || '[SCAN COMPLETE] Arbitrage scan completed successfully.');
      } else {
        appendLog('error', 'One-shot scan failed.');
      }
    } catch (err) {
      appendLog('error', `Scan error: ${err.message}`);
    } finally {
      scanBtn.disabled = false;
      scanBtn.innerHTML = `<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.35-4.35"/></svg> One-Shot Scan`;
    }
  });

  // Clear Logs
  clearLogsBtn.addEventListener('click', () => {
    terminalOutput.innerHTML = '';
  });

  // Search Filter
  logSearchInput.addEventListener('input', (e) => {
    const term = e.target.value.toLowerCase();
    document.querySelectorAll('.log-line').forEach(line => {
      if (line.innerText.toLowerCase().includes(term)) {
        line.style.display = 'flex';
      } else {
        line.style.display = 'none';
      }
    });
  });

  // Save Config
  saveConfigBtn.addEventListener('click', async () => {
    // Validate cap values <= 10
    let maxPos = parseFloat(inputMaxPosition.value) || 10.0;
    if (maxPos > 10.0) {
      maxPos = 10.0;
      inputMaxPosition.value = "10.0";
    }

    let gasBud = parseFloat(inputGasBudget.value) || 10.0;
    if (gasBud > 10.0) {
      gasBud = 10.0;
      inputGasBudget.value = "10.0";
    }

    const envData = {
      MAX_POSITION_USD: maxPos.toFixed(1),
      GAS_BUDGET_USD: gasBud.toFixed(1),
      MIN_PROFIT_USD: (parseFloat(inputMinProfit.value) || 0.5).toFixed(1),
      SCAN_INTERVAL: (parseFloat(inputScanInterval.value) || 5.0).toFixed(1),
      ACTIVE_CHAIN: selectActiveChain.value,
      DRY_RUN: selectDryRun.value
    };

    appendLog('system', 'Saving updated environment parameters...');
    const res = await window.electronAPI.saveEnv(envData);
    if (res.success) {
      appendLog('system', 'Environment parameters successfully saved & applied.');
      loadConfig();
    } else {
      appendLog('error', `Failed to save configuration: ${res.error}`);
    }
  });

  // Listeners for IPC
  window.electronAPI.onLogData((log) => {
    appendLog(log.type, log.data);
  });

  window.electronAPI.onStatusUpdate((status) => {
    updateBotStatusUI(status.running);
  });

  async function checkBotStatus() {
    const status = await window.electronAPI.getStatus();
    updateBotStatusUI(status.running);
  }

  function updateBotStatusUI(running) {
    isRunning = running;
    if (running) {
      statusBadge.classList.add('active');
      statusText.innerText = 'RUNNING';
      toggleBotBtn.className = 'btn btn-danger';
      toggleBotBtn.innerHTML = `<svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor"><rect x="6" y="6" width="12" height="12"/></svg> Stop Arbitrage Bot`;
    } else {
      statusBadge.classList.remove('active');
      statusText.innerText = 'STOPPED';
      toggleBotBtn.className = 'btn btn-primary';
      toggleBotBtn.innerHTML = `<svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor"><polygon points="5 3 19 12 5 21 5 3"/></svg> Start Arbitrage Bot`;
    }
  }

  async function loadConfig() {
    const env = await window.electronAPI.getEnv();
    if (env) {
      const maxPos = env.MAX_POSITION_USD || '10.0';
      const gasBud = env.GAS_BUDGET_USD || '10.0';
      const minProfit = env.MIN_PROFIT_USD || '0.5';
      const scanInt = env.SCAN_INTERVAL || '5.0';
      const activeChain = env.ACTIVE_CHAIN || 'ethereum';
      const dryRun = env.DRY_RUN || 'true';

      metricMaxPosition.innerText = `$${parseFloat(maxPos).toFixed(2)}`;
      metricGasBudget.innerText = `$${parseFloat(gasBud).toFixed(2)}`;
      metricMinProfit.innerText = `$${parseFloat(minProfit).toFixed(2)}`;
      metricActiveChain.innerText = activeChain.toUpperCase();

      inputMaxPosition.value = maxPos;
      inputGasBudget.value = gasBud;
      inputMinProfit.value = minProfit;
      inputScanInterval.value = scanInt;
      selectActiveChain.value = activeChain;
      selectDryRun.value = dryRun;
    }
  }

  function appendLog(type, text) {
    if (!text) return;
    const line = document.createElement('div');
    line.className = 'log-line';
    
    const timeSpan = document.createElement('span');
    timeSpan.className = 'log-time';
    timeSpan.innerText = new Date().toLocaleTimeString();

    const contentSpan = document.createElement('span');
    contentSpan.className = `log-type-${type}`;
    contentSpan.innerText = text.trim();

    line.appendChild(timeSpan);
    line.appendChild(contentSpan);
    terminalOutput.appendChild(line);

    terminalOutput.scrollTop = terminalOutput.scrollHeight;
  }
});
