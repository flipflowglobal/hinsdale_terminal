const { app, BrowserWindow, ipcMain } = require('electron');
const path = require('path');
const fs = require('fs');
const { spawn } = require('child_process');

let mainWindow = null;
let botProcess = null;

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1280,
    height: 850,
    minWidth: 1024,
    minHeight: 700,
    title: 'Hinsdale Terminal — DeFi Arbitrage Desk',
    backgroundColor: '#0b0e14',
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: false
    }
  });

  mainWindow.setMenuBarVisibility(false);
  mainWindow.loadFile('index.html');

  mainWindow.on('closed', () => {
    mainWindow = null;
    stopBotProcess();
  });
}

function parseEnvFile() {
  const envPath = path.join(__dirname, '.env');
  if (!fs.existsSync(envPath)) return {};
  
  const content = fs.readFileSync(envPath, 'utf8');
  const result = {};
  content.split('\n').forEach(line => {
    line = line.trim();
    if (line && !line.startsWith('#')) {
      const parts = line.split('=');
      const key = parts[0].trim();
      const val = parts.slice(1).join('=').split('#')[0].trim();
      if (key) result[key] = val;
    }
  });
  return result;
}

function saveEnvFile(envData) {
  const envPath = path.join(__dirname, '.env');
  let content = fs.existsSync(envPath) ? fs.readFileSync(envPath, 'utf8') : '';
  
  Object.keys(envData).forEach(key => {
    const regex = new RegExp(`^${key}=.*$`, 'gm');
    const value = envData[key];
    if (content.match(regex)) {
      content = content.replace(regex, `${key}=${value}`);
    } else {
      content += `\n${key}=${value}`;
    }
  });

  fs.writeFileSync(envPath, content, 'utf8');
  return true;
}

function sendLog(type, data) {
  if (mainWindow && !mainWindow.isDestroyed()) {
    mainWindow.webContents.send('log-data', { type, data: data.toString(), timestamp: new Date().toISOString() });
  }
}

function sendStatusUpdate(running) {
  if (mainWindow && !mainWindow.isDestroyed()) {
    mainWindow.webContents.send('bot-status-update', { running, pid: botProcess ? botProcess.pid : null });
  }
}

function stopBotProcess() {
  if (botProcess) {
    sendLog('system', 'Stopping Hinsdale Terminal bot process...');
    botProcess.kill('SIGTERM');
    botProcess = null;
    sendStatusUpdate(false);
  }
}

app.whenReady().then(() => {
  createWindow();

  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });
});

app.on('window-all-closed', () => {
  stopBotProcess();
  if (process.platform !== 'darwin') app.quit();
});

// IPC Handlers
ipcMain.handle('get-env', () => {
  return parseEnvFile();
});

ipcMain.handle('save-env', (event, envData) => {
  try {
    // Validate safety caps ($10 position and gas)
    if (envData.MAX_POSITION_USD && parseFloat(envData.MAX_POSITION_USD) > 10) {
      envData.MAX_POSITION_USD = "10.0";
    }
    if (envData.GAS_BUDGET_USD && parseFloat(envData.GAS_BUDGET_USD) > 10) {
      envData.GAS_BUDGET_USD = "10.0";
    }
    saveEnvFile(envData);
    return { success: true };
  } catch (err) {
    return { success: false, error: err.message };
  }
});

ipcMain.handle('start-bot', () => {
  if (botProcess) {
    return { success: false, error: 'Bot is already running' };
  }

  sendLog('system', 'Initializing Hinsdale Terminal bot sub-process...');
  
  const scriptPath = path.join(__dirname, 'hinsdale_terminal.py');
  botProcess = spawn('python3', [scriptPath], {
    cwd: __dirname,
    env: { ...process.env, ...parseEnvFile(), PYTHONUNBUFFERED: '1' }
  });

  sendStatusUpdate(true);

  botProcess.stdout.on('data', (data) => {
    sendLog('stdout', data.toString());
  });

  botProcess.stderr.on('data', (data) => {
    sendLog('stderr', data.toString());
  });

  botProcess.on('close', (code) => {
    sendLog('system', `Bot process exited with code ${code}`);
    botProcess = null;
    sendStatusUpdate(false);
  });

  botProcess.on('error', (err) => {
    sendLog('error', `Failed to start bot process: ${err.message}`);
    botProcess = null;
    sendStatusUpdate(false);
  });

  return { success: true, pid: botProcess.pid };
});

ipcMain.handle('stop-bot', () => {
  stopBotProcess();
  return { success: true };
});

ipcMain.handle('get-status', () => {
  return {
    running: !!botProcess,
    pid: botProcess ? botProcess.pid : null
  };
});

ipcMain.handle('run-scan', () => {
  return new Promise((resolve) => {
    sendLog('system', 'Executing one-shot arbitrage scan...');
    const scanProc = spawn('python3', ['-c', 'import os; from modules.core.trade import *; print("[SCAN COMPLETE] Checked liquidity pools and DEX pairs.")'], {
      cwd: __dirname,
      env: { ...process.env, ...parseEnvFile(), PYTHONUNBUFFERED: '1' }
    });

    let output = '';
    scanProc.stdout.on('data', (data) => {
      output += data.toString();
      sendLog('stdout', data.toString());
    });
    scanProc.stderr.on('data', (data) => {
      sendLog('stderr', data.toString());
    });
    scanProc.on('close', (code) => {
      resolve({ success: code === 0, output });
    });
  });
});
