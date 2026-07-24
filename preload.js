const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('electronAPI', {
  getEnv: () => ipcRenderer.invoke('get-env'),
  saveEnv: (envData) => ipcRenderer.invoke('save-env', envData),
  startBot: () => ipcRenderer.invoke('start-bot'),
  stopBot: () => ipcRenderer.invoke('stop-bot'),
  getStatus: () => ipcRenderer.invoke('get-status'),
  runScan: () => ipcRenderer.invoke('run-scan'),
  onLogData: (callback) => {
    ipcRenderer.on('log-data', (event, value) => callback(value));
  },
  onStatusUpdate: (callback) => {
    ipcRenderer.on('bot-status-update', (event, value) => callback(value));
  }
});
