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
const yamlEditor = document.getElementById('yamlEditor');
const editBtn = document.getElementById('editBtn');
const saveEditBtn = document.getElementById('saveEditBtn');
const cancelEditBtn = document.getElementById('cancelEditBtn');
const editToolbar = document.getElementById('editToolbar');
const saveStatus = document.getElementById('saveStatus');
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

// ===== 测试样例 =====

const sampleList = document.getElementById('sampleList');

async function loadSamples() {
    try {
        const response = await fetch('/api/samples');
        const data = await response.json();
        const samples = data.samples || [];

        if (samples.length === 0) {
            sampleList.innerHTML = '<span class="sample-loading">暂无测试样例</span>';
            return;
        }

        sampleList.innerHTML = '';
        samples.forEach((sample) => {
            const chip = document.createElement('span');
            chip.className = 'sample-chip';
            chip.textContent = sample.name;
            chip.title = `点击加载 ${sample.name}（${formatFileSize(sample.size)}）`;
            chip.addEventListener('click', async () => {
                await loadSampleFile(sample);
            });
            sampleList.appendChild(chip);
        });
    } catch (err) {
        sampleList.innerHTML = '<span class="sample-loading">加载失败</span>';
    }
}

async function loadSampleFile(sample) {
    // 高亮选中
    document.querySelectorAll('.sample-chip').forEach(c => c.classList.remove('active'));
    const clicked = [...sampleList.children].find(c => c.textContent === sample.name);
    if (clicked) clicked.classList.add('active');

    try {
        const response = await fetch(`/api/samples/${encodeURIComponent(sample.name)}`);
        if (!response.ok) throw new Error('加载失败');
        const blob = await response.blob();
        const file = new File([blob], sample.name, { type: blob.type || 'application/octet-stream' });
        handleFileSelect(file);
    } catch (err) {
        alert('加载测试样例失败：' + err.message);
    }
}

// 页面加载时获取样例列表
loadSamples();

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

// ===== 在线编辑 YAML =====

editBtn.addEventListener('click', () => {
    // 切换到编辑模式
    const content = yamlPreview.textContent;
    yamlEditor.value = content;
    yamlPreview.style.display = 'none';
    yamlEditor.style.display = 'block';
    editToolbar.style.display = 'flex';
    editBtn.style.display = 'none';
    copyBtn.style.display = 'none';
    saveStatus.textContent = '';
    saveStatus.className = 'save-status';
    yamlEditor.focus();
});

cancelEditBtn.addEventListener('click', () => {
    exitEditMode();
});

saveEditBtn.addEventListener('click', async () => {
    if (!currentTaskId) return;

    saveEditBtn.disabled = true;
    saveEditBtn.textContent = '保存中...';
    saveStatus.textContent = '正在保存...';
    saveStatus.className = 'save-status';

    try {
        const response = await fetch(`/api/save/${currentTaskId}`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ content: yamlEditor.value }),
        });

        const data = await response.json();

        if (response.ok) {
            const filePath = data.file_path || '';
            let msg = '✓ 保存成功 → ' + (filePath || 'output/');
            if (data.yaml_valid === false) msg += '（YAML 格式需修正，Word 未同步）';
            else if (data.docx_updated) msg += '，Word 已同步';
            saveStatus.textContent = msg;
            saveStatus.className = 'save-status success';
            // 更新预览内容
            yamlPreview.textContent = yamlEditor.value;
            // 延迟退出编辑模式
            setTimeout(() => {
                exitEditMode();
                saveEditBtn.textContent = '💾 保存修改';
                saveEditBtn.disabled = false;
            }, 800);
        } else {
            saveStatus.textContent = '✗ ' + (data.error || '保存失败');
            saveStatus.className = 'save-status error';
            saveEditBtn.textContent = '💾 保存修改';
            saveEditBtn.disabled = false;
        }
    } catch (err) {
        saveStatus.textContent = '✗ 网络错误，请重试';
        saveStatus.className = 'save-status error';
        saveEditBtn.textContent = '💾 保存修改';
        saveEditBtn.disabled = false;
    }
});

function exitEditMode() {
    yamlPreview.style.display = 'block';
    yamlEditor.style.display = 'none';
    editToolbar.style.display = 'none';
    editBtn.style.display = '';
    copyBtn.style.display = '';
    saveStatus.textContent = '';
    saveStatus.className = 'save-status';
}

// ===== 角色台词导出 =====

const exportLinesBtn = document.getElementById('exportLinesBtn');
const modalOverlay = document.getElementById('modalOverlay');
const modalClose = document.getElementById('modalClose');
const modalCancel = document.getElementById('modalCancel');
const modalExport = document.getElementById('modalExport');
const characterGrid = document.getElementById('characterGrid');
let selectedCharacters = [];

exportLinesBtn.addEventListener('click', async () => {
    if (!currentTaskId) return;
    selectedCharacters = [];
    modalExport.disabled = true;

    // 显示弹窗
    modalOverlay.style.display = 'flex';
    characterGrid.innerHTML = '<div class="loading-chars">加载角色列表...</div>';

    // 获取角色列表
    try {
        const response = await fetch(`/api/characters/${currentTaskId}`);
        const data = await response.json();
        const characters = data.characters || [];

        if (characters.length === 0) {
            characterGrid.innerHTML = '<div class="loading-chars">没有角色信息</div>';
            return;
        }

        characterGrid.innerHTML = '';
        characters.forEach((char, index) => {
            const chip = document.createElement('div');
            chip.className = 'character-chip';
            chip.innerHTML = `
                <div class="chip-check"></div>
                <div class="chip-info">
                    <div class="chip-name">${escapeHtml(char.name)}</div>
                    <div class="chip-desc">${escapeHtml(char.description || '')}</div>
                </div>
                <span class="chip-role">${escapeHtml(char.role || '')}</span>
            `;
            chip.addEventListener('click', () => {
                chip.classList.toggle('selected');
                const checkDiv = chip.querySelector('.chip-check');
                if (chip.classList.contains('selected')) {
                    checkDiv.textContent = '✓';
                    selectedCharacters.push(char.name);
                } else {
                    checkDiv.textContent = '';
                    selectedCharacters = selectedCharacters.filter(n => n !== char.name);
                }
                modalExport.disabled = selectedCharacters.length === 0;
            });
            characterGrid.appendChild(chip);
        });
    } catch (err) {
        characterGrid.innerHTML = '<div class="loading-chars">加载失败，请重试</div>';
    }
});

function closeModal() {
    modalOverlay.style.display = 'none';
    selectedCharacters = [];
    modalExport.disabled = true;
}

modalClose.addEventListener('click', closeModal);
modalCancel.addEventListener('click', closeModal);
modalOverlay.addEventListener('click', (e) => {
    if (e.target === modalOverlay) closeModal();
});

modalExport.addEventListener('click', async () => {
    if (selectedCharacters.length === 0) return;

    modalExport.disabled = true;
    modalExport.textContent = '导出中...';

    for (let i = 0; i < selectedCharacters.length; i++) {
        const name = selectedCharacters[i];
        try {
            // 使用 <a> 标签触发下载，避免浏览器拦截多个 window.open
            const a = document.createElement('a');
            a.href = `/api/export_lines/${currentTaskId}/${encodeURIComponent(name)}`;
            a.download = `${name}_台词.txt`;
            a.style.display = 'none';
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            // 每个下载之间间隔一小段时间，避免浏览器拦截
            if (i < selectedCharacters.length - 1) {
                await new Promise(resolve => setTimeout(resolve, 300));
            }
        } catch (err) {
            console.error('导出失败:', name, err);
        }
    }

    // 短暂延迟后关闭弹窗
    setTimeout(() => {
        closeModal();
        modalExport.textContent = '导出台词';
        modalExport.disabled = true;
    }, 500);
});

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function resetAll() {
    selectedFile = null;
    currentTaskId = null;
    fileInput.value = '';
    selectedCharacters = [];

    uploadArea.style.display = '';
    fileInfo.style.display = 'none';
    uploadSection.style.display = 'block';
    progressSection.style.display = 'none';
    resultSection.style.display = 'none';
    errorSection.style.display = 'none';
    modalOverlay.style.display = 'none';

    // 重置编辑状态
    exitEditMode();
    yamlEditor.value = '';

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
