/**
 * AI 小说转剧本工具 - 前端交互逻辑
 */

// DOM 元素
const uploadArea = document.getElementById('uploadArea');
const fileInput = document.getElementById('fileInput');
const selectBtn = document.getElementById('selectBtn');
const fileInfo = document.getElementById('fileInfo');
const fileName = document.getElementById('fileName');
const fileSize = document.getElementById('fileSize');
const fileIcon = document.getElementById('fileIcon');
const removeFile = document.getElementById('removeFile');
const convertBtn = document.getElementById('convertBtn');

const uploadSection = document.getElementById('uploadSection');
const progressSection = document.getElementById('progressSection');
const resultSection = document.getElementById('resultSection');
const errorSection = document.getElementById('errorSection');

const progressFill = document.getElementById('progressFill');
const progressPercent = document.getElementById('progressPercent');
const progressMessage = document.getElementById('progressMessage');
const progressTitle = document.getElementById('progressTitle');

const yamlPreview = document.getElementById('yamlPreview');
const resultStats = document.getElementById('resultStats');
const downloadBtn = document.getElementById('downloadBtn');
const downloadDocxBtn = document.getElementById('downloadDocxBtn');
const copyBtn = document.getElementById('copyBtn');
const newTaskBtn = document.getElementById('newTaskBtn');
const retryBtn = document.getElementById('retryBtn');
const errorMessage = document.getElementById('errorMessage');

// 状态
let selectedFile = null;
let currentTaskId = null;
let pollInterval = null;

// 文件类型图标映射
const FILE_ICONS = {
    '.txt': '📄',
    '.pdf': '📕',
    '.docx': '📘',
    '.doc': '📘',
};

// ===== 文件选择 =====

selectBtn.addEventListener('click', (e) => {
    e.stopPropagation();
    fileInput.click();
});

uploadArea.addEventListener('click', () => {
    fileInput.click();
});

fileInput.addEventListener('change', (e) => {
    if (e.target.files.length > 0) {
        handleFileSelect(e.target.files[0]);
    }
});

// 拖拽上传
uploadArea.addEventListener('dragover', (e) => {
    e.preventDefault();
    uploadArea.classList.add('drag-over');
});

uploadArea.addEventListener('dragleave', () => {
    uploadArea.classList.remove('drag-over');
});

uploadArea.addEventListener('drop', (e) => {
    e.preventDefault();
    uploadArea.classList.remove('drag-over');
    if (e.dataTransfer.files.length > 0) {
        handleFileSelect(e.dataTransfer.files[0]);
    }
});

function handleFileSelect(file) {
    const ext = '.' + file.name.split('.').pop().toLowerCase();
    const allowedExts = ['.txt', '.pdf', '.docx', '.doc'];

    if (!allowedExts.includes(ext)) {
        alert('不支持的文件格式！请上传 TXT、PDF 或 Word 文件。');
        return;
    }

    selectedFile = file;
    fileIcon.textContent = FILE_ICONS[ext] || '📄';
    fileName.textContent = file.name;
    fileSize.textContent = formatFileSize(file.size);

    uploadArea.style.display = 'none';
    fileInfo.style.display = 'block';
}

removeFile.addEventListener('click', () => {
    selectedFile = null;
    fileInput.value = '';
    uploadArea.style.display = '';
    fileInfo.style.display = 'none';
});

// ===== 转换流程 =====

convertBtn.addEventListener('click', startConversion);

async function startConversion() {
    if (!selectedFile) return;

    convertBtn.disabled = true;

    // 上传文件
    const formData = new FormData();
    formData.append('file', selectedFile);

    try {
        const response = await fetch('/api/upload', {
            method: 'POST',
            body: formData,
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || '上传失败');
        }

        currentTaskId = data.task_id;
        showProgress();
        startPolling();
    } catch (err) {
        showError(err.message);
    }
}

function showProgress() {
    uploadSection.style.display = 'none';
    progressSection.style.display = 'block';
    resultSection.style.display = 'none';
    errorSection.style.display = 'none';
    progressSection.classList.add('processing');
}

function startPolling() {
    pollInterval = setInterval(async () => {
        try {
            const response = await fetch(`/api/status/${currentTaskId}`);
            const data = await response.json();

            updateProgress(data);

            if (data.status === 'completed') {
                clearInterval(pollInterval);
                await showResult();
            } else if (data.status === 'error') {
                clearInterval(pollInterval);
                showError(data.error || '转换过程中发生错误');
            }
        } catch (err) {
            // 网络错误时继续轮询
            console.error('轮询失败:', err);
        }
    }, 1000);
}

function updateProgress(data) {
    const percent = data.progress || 0;
    progressFill.style.width = percent + '%';
    progressPercent.textContent = percent + '%';
    progressMessage.textContent = data.message || '处理中...';

    // 更新步骤状态
    updateSteps(percent);
}

function updateSteps(percent) {
    const steps = [
        { el: document.getElementById('step1'), threshold: 10 },
        { el: document.getElementById('step2'), threshold: 25 },
        { el: document.getElementById('step3'), threshold: 40 },
        { el: document.getElementById('step4'), threshold: 90 },
    ];

    steps.forEach((step, i) => {
        step.el.classList.remove('active', 'done');
        if (percent >= step.threshold) {
            const nextThreshold = steps[i + 1]?.threshold || 100;
            if (percent >= nextThreshold) {
                step.el.classList.add('done');
            } else {
                step.el.classList.add('active');
            }
        }
    });
}

async function showResult() {
    progressSection.classList.remove('processing');

    // 获取预览内容
    try {
        const response = await fetch(`/api/preview/${currentTaskId}`);
        const data = await response.json();
        yamlPreview.textContent = data.content || '无法加载预览';
    } catch (err) {
        yamlPreview.textContent = '预览加载失败';
    }

    // 获取最终状态
    try {
        const response = await fetch(`/api/status/${currentTaskId}`);
        const data = await response.json();

        let statsHtml = '';
        if (data.details) {
            if (data.details.chapter_count) {
                statsHtml += `<span class="stat-item">📖 <strong>${data.details.chapter_count}</strong> 章节</span>`;
            }
            if (data.details.character_count) {
                statsHtml += `<span class="stat-item">👤 <strong>${data.details.character_count}</strong> 角色</span>`;
            }
        }
        resultStats.innerHTML = statsHtml;
    } catch (err) {
        // 忽略
    }

    progressSection.style.display = 'none';
    resultSection.style.display = 'block';
}

function showError(message) {
    progressSection.style.display = 'none';
    uploadSection.style.display = 'none';
    errorSection.style.display = 'block';
    errorMessage.textContent = message;
}

// ===== 结果操作 =====

downloadBtn.addEventListener('click', () => {
    if (currentTaskId) {
        window.location.href = `/api/download/${currentTaskId}`;
    }
});

downloadDocxBtn.addEventListener('click', () => {
    if (currentTaskId) {
        window.location.href = `/api/download_docx/${currentTaskId}`;
    }
});

copyBtn.addEventListener('click', () => {
    const text = yamlPreview.textContent;
    navigator.clipboard.writeText(text).then(() => {
        copyBtn.textContent = '已复制 ✓';
        setTimeout(() => { copyBtn.textContent = '复制'; }, 2000);
    });
});

newTaskBtn.addEventListener('click', resetAll);
retryBtn.addEventListener('click', resetAll);

function resetAll() {
    selectedFile = null;
    currentTaskId = null;
    fileInput.value = '';

    uploadArea.style.display = '';
    fileInfo.style.display = 'none';
    uploadSection.style.display = 'block';
    progressSection.style.display = 'none';
    resultSection.style.display = 'none';
    errorSection.style.display = 'none';

    convertBtn.disabled = false;
    progressFill.style.width = '0%';
    progressPercent.textContent = '0%';

    document.querySelectorAll('.step').forEach(s => {
        s.classList.remove('active', 'done');
    });
}

// ===== 工具函数 =====

function formatFileSize(bytes) {
    if (bytes < 1024) return bytes + ' B';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
    return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
}
