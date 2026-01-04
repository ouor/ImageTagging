const { app, BrowserWindow, ipcMain, dialog } = require('electron');
const path = require('path');
const { spawn } = require('child_process');
const http = require('http');

let mainWindow;
let pythonProcess;

const PY_HOST = '127.0.0.1';
const PY_PORT = 8000;

// IPC Handler for Directory Selection
ipcMain.handle('dialog:openDirectory', async () => {
    const { canceled, filePaths } = await dialog.showOpenDialog(mainWindow, {
        properties: ['openDirectory']
    });
    if (canceled) {
        return null;
    } else {
        return filePaths[0];
    }
});

function startPythonSubprocess() {
    const scriptPath = path.join(__dirname, '../backend/main.py');
    console.log('Starting Python Backend from:', scriptPath);

    // 윈도우에서는 'python' 명령어를 사용 (python3가 아닐 수 있음)
    pythonProcess = spawn('python', [scriptPath], {
        cwd: path.join(__dirname, '../backend'),
        // stdio: 'inherit' // 로그를 부모 프로세스 터미널에 출력하려면 이것도 좋음
    });

    pythonProcess.stdout.on('data', (data) => {
        console.log(`[Python]: ${data.toString()}`);
    });

    pythonProcess.stderr.on('data', (data) => {
        console.error(`[Python ERR]: ${data.toString()}`);
    });

    pythonProcess.on('close', (code) => {
        console.log(`Python process exited with code ${code}`);
    });

    pythonProcess.on('error', (err) => {
        console.error('Failed to start python process:', err);
    });
}

function waitForPythonServer(callback) {
    console.log('Waiting for Python Backend to be ready...');
    const checkInterval = setInterval(() => {
        const req = http.get(`http://${PY_HOST}:${PY_PORT}/api/health`, (res) => {
            if (res.statusCode === 200) {
                clearInterval(checkInterval);
                console.log('Python Backend is ready!');
                callback();
            }
        });

        req.on('error', (err) => {
            // 아직 서버가 안 떴음
        });

        req.end();
    }, 500);
}

function createWindow() {
    mainWindow = new BrowserWindow({
        width: 1200,
        height: 800,
        webPreferences: {
            preload: path.join(__dirname, 'preload.js'),
            nodeIntegration: false,
            contextIsolation: true,
        },
    });

    // 개발 환경에서는 Vue Dev Server (Vite 기본 포트 5173 5174 등) 로드
    // 사용자가 npm run dev를 따로 실행해야 할 수도 있음.
    const VUE_URL = 'http://localhost:5173';

    mainWindow.loadURL(VUE_URL).catch((err) => {
        console.log('Vue Dev Server is not accessible. Please run "npm run dev" in "front" directory.');
        // Failover to a simple file or message
        mainWindow.loadURL('data:text/html;charset=utf-8,<html><body><h2>Vue server not running</h2><p>Please run <code>npm run dev</code> in the front directory and restart electron.</p></body></html>');
    });

    mainWindow.on('closed', () => {
        mainWindow = null;
    });
}

app.whenReady().then(() => {
    startPythonSubprocess();
    waitForPythonServer(() => {
        createWindow();
    });
});

app.on('window-all-closed', () => {
    if (process.platform !== 'darwin') {
        app.quit();
    }
});

app.on('will-quit', () => {
    if (pythonProcess) {
        pythonProcess.kill();
    }
});
