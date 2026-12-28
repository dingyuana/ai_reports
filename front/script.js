document.addEventListener('DOMContentLoaded', () => {
    const API_BASE_URL = window.location.origin;
    const escapeHtml = (value) => String(value ?? '').replace(/[&<>"']/g, (character) => ({
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#39;'
    })[character]);

    // 检查登录状态
    const token = localStorage.getItem('access_token');
    const userInfo = JSON.parse(localStorage.getItem('user_info') || '{}');
    
    if (!token) {
        window.location.href = '/login.html';
        return;
    }

    // 显示用户信息
    const userInfoEl = document.getElementById('user-info');
    const usernameEl = userInfoEl.querySelector('.username');
    const roleTagEl = userInfoEl.querySelector('.role-tag');
    const logoutBtn = document.getElementById('logout-btn');
    
    usernameEl.textContent = userInfo.username || '未知用户';
    
    // 设置角色标签
    const roleMap = {
        'user': '普通用户',
        'admin': '管理员',
        'super_admin': '超级管理员'
    };
    roleTagEl.textContent = roleMap[userInfo.role] || '用户';
    
    // 根据角色控制界面显示
    if (userInfo.role === 'admin' || userInfo.role === 'super_admin') {
        // 管理员角色：隐藏系统功能，显示管理入口
        document.querySelector('.panel-left').style.display = 'none';
        document.querySelector('.panel-center').style.display = 'none';
        document.querySelector('.panel-right').style.display = 'none';
        document.querySelector('.control-bar').style.display = 'none';
        
        // 添加管理入口
        const mainContent = document.querySelector('.main-content');
        mainContent.innerHTML = `
            <div class="panel admin-panel" style="grid-column: span 3;">
                <div class="panel-header">
                    <div class="panel-title">
                        <i class="fas fa-users"></i>
                        <h2>管理功能</h2>
                    </div>
                </div>
                <div class="admin-menu" style="flex: 1; display: flex; flex-direction: column; padding: 1rem; gap: 0.5rem;">
                    <a href="/admin_users.html" class="admin-menu-item" style="display: flex; align-items: center; gap: 0.75rem; padding: 1rem; background: rgba(0, 212, 255, 0.1); border-radius: 12px; color: white; text-decoration: none; transition: all 0.3s;">
                        <span class="icon" style="font-size: 1.5rem;">👥</span>
                        <span style="font-size: 1rem; font-weight: 500;">用户管理</span>
                    </a>
                    <a href="/admin_dashboard.html" class="admin-menu-item" style="display: flex; align-items: center; gap: 0.75rem; padding: 1rem; background: rgba(0, 212, 255, 0.1); border-radius: 12px; color: white; text-decoration: none; transition: all 0.3s;">
                        <span class="icon" style="font-size: 1.5rem;">📊</span>
                        <span style="font-size: 1rem; font-weight: 500;">数据统计</span>
                    </a>
                    <a href="/admin_logs.html" class="admin-menu-item" style="display: flex; align-items: center; gap: 0.75rem; padding: 1rem; background: rgba(0, 212, 255, 0.1); border-radius: 12px; color: white; text-decoration: none; transition: all 0.3s;">
                        <span class="icon" style="font-size: 1.5rem;">📋</span>
                        <span style="font-size: 1rem; font-weight: 500;">日志管理</span>
                    </a>
                </div>
            </div>
        `;
    }
    
    // 退出登录
    logoutBtn.addEventListener('click', () => {
        localStorage.removeItem('access_token');
        localStorage.removeItem('user_info');
        window.location.href = '/login.html';
    });

    // API请求辅助函数
    async function apiRequest(url, options = {}) {
        const headers = {
            'Authorization': `Bearer ${token}`,
            ...options.headers
        };
        
        const response = await fetch(url, { ...options, headers });
        
        if (response.status === 401) {
            localStorage.removeItem('access_token');
            localStorage.removeItem('user_info');
            window.location.href = '/login.html';
            return null;
        }
        
        return response;
    }

    // Toast通知函数
    function showToast(message, type = 'success') {
        const toastContainer = document.getElementById('toast-container');
        const toast = document.createElement('div');
        toast.className = `toast ${type}`;
        
        const iconMap = {
            'success': 'fas fa-check-circle',
            'error': 'fas fa-exclamation-circle',
            'warning': 'fas fa-exclamation-triangle',
            'info': 'fas fa-info-circle'
        };
        
        toast.innerHTML = `
            <i class="${iconMap[type]}"></i>
            <span class="toast-message">${message}</span>
        `;
        
        toastContainer.appendChild(toast);
        
        setTimeout(() => {
            toast.remove();
        }, 4000);
    }

    let selectedDirectory = null;
    let gradingAbortController = null;

    // 左侧面板元素
    const directoryListEl = document.getElementById('directory-list');
    const dirLoadingEl = document.getElementById('dir-loading');
    const uploadBtn = document.getElementById('upload-btn');
    const fileInput = document.getElementById('file-input');
    const uploadDirBtn = document.getElementById('upload-dir-btn');
    const dirInput = document.getElementById('dir-input');
    const deleteAllOriginalBtn = document.getElementById('delete-all-original-btn');
    
    // 中间面板元素
    const criteriaFormEl = document.getElementById('criteria-form');
    const criteriaInputEl = document.getElementById('criteria-input');
    const criteriaPreviewContentEl = document.getElementById('criteria-preview-content');
    const criteriaStatusEl = document.getElementById('criteria-status');
    const addMarkingsCheckbox = document.getElementById('option-add-markings');
    const aiReviewCheckbox = document.getElementById('option-ai-review');
    const autoGradingCheckbox = document.getElementById('option-auto-grading');

    // 右侧面板元素
    const gradedLoadingEl = document.getElementById('graded-loading');
    const gradedListEl = document.getElementById('graded-list');

    // 提交按钮
    const submitGradingBtn = document.getElementById('submit-grading-btn');

    // 结果面板元素
    const resultsContainerEl = document.getElementById('results-container');
    const resultsTitleEl = document.getElementById('results-title');
    const reportListEl = document.getElementById('report-list');
    const reportLoadingEl = document.getElementById('report-loading');
    const gradingProgress = document.getElementById('grading-progress');
    const progressFill = gradingProgress.querySelector('.progress-fill');
    const progressText = gradingProgress.querySelector('.progress-text');
    const templatePreviewModal = document.getElementById('template-preview-modal');
    const templatePreviewList = document.getElementById('template-preview-list');
    const templatePreviewConfirmBtn = document.getElementById('template-preview-confirm');
    const templatePreviewCancelBtn = document.getElementById('template-preview-cancel');
    const templatePreviewCloseBtn = document.getElementById('template-preview-close');

    /**
     * 通用函数：创建文件/目录树
     */
    function createTreeView(items, container, isStudentReports) {
        container.innerHTML = '';
        if (items.length === 0) {
            container.innerHTML = '<p style="padding: 1rem; text-align: center; color: #64748b;">未找到任何项目。</p>';
            return;
        }

        const tree = document.createElement('ul');
        tree.className = 'tree';
        items.forEach(item => {
            const itemLi = document.createElement('li');
            itemLi.className = 'tree-item is-directory';
            itemLi.dataset.directoryName = item.name;

            const itemRow = document.createElement('div');
            itemRow.className = 'tree-row';
            const fileCount = item.files ? item.files.length : 0;
            
            const downloadButtonHtml = !isStudentReports
                ? `<button class="btn btn-secondary btn-sm download-btn" data-download-dir="${item.name}">
                    <i class="fas fa-download"></i>
                    下载
                   </button>`
                : '';
            
            const deleteButtonHtml = `<button class="btn btn-outline btn-sm delete-btn" 
                data-delete-dir="${item.name}" 
                data-delete-type="${isStudentReports ? 'student' : 'graded'}">
                <i class="fas fa-trash"></i>
                删除
                </button>`;

            itemRow.innerHTML = `
                <span class="caret"></span>
                <span class="icon folder-icon"></span>
                <span class="name" title="${item.name}">${item.name}</span>
                <span class="file-count">(${fileCount}个)</span>
                ${downloadButtonHtml}
                ${deleteButtonHtml}
            `;

            const fileUl = document.createElement('ul');
            fileUl.className = 'nested-list';

            if (item.files && item.files.length > 0) {
                item.files.forEach(file => {
                    const fileLi = document.createElement('li');
                    fileLi.className = 'tree-item is-file';
                    const safeFile = escapeHtml(file);
                    
                    const fileHtml = !isStudentReports 
                        ? `<a href="${API_BASE_URL}/graded_reports/${encodeURIComponent(item.name)}/${encodeURIComponent(file)}" target="_blank" rel="noopener noreferrer" class="name" title="${safeFile}">${safeFile}</a>`
                        : `<span class="name" title="${safeFile}">${safeFile}</span>`;

                    fileLi.innerHTML = `
                        <div class="tree-row">
                            <span class="icon file-icon"></span>
                            ${fileHtml}
                        </div>
                    `;
                    fileUl.appendChild(fileLi);
                });
            } else {
                const emptyLi = document.createElement('li');
                emptyLi.className = 'tree-item is-empty';
                emptyLi.innerHTML = `<div class="tree-row" style="cursor: default; color: #64748b;">此目录为空</div>`;
                fileUl.appendChild(emptyLi);
            }
            
            itemLi.appendChild(itemRow);
            itemLi.appendChild(fileUl);
            tree.appendChild(itemLi);
        });
        container.appendChild(tree);
    }

    /**
     * 获取并渲染待批阅报告目录
     */
    async function fetchAndRenderStudentReports() {
        dirLoadingEl.classList.remove('hidden');
        directoryListEl.innerHTML = '';
        try {
            const response = await apiRequest(`${API_BASE_URL}/api/reports/`);
            if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);
            const directories = await response.json();
            createTreeView(directories, directoryListEl, true);
        } catch (error) {
            console.error('获取待批阅报告失败:', error);
            directoryListEl.innerHTML = `<p style="padding: 1rem; text-align: center; color: #ef4444;">无法加载目录列表。</p>`;
        } finally {
            dirLoadingEl.classList.add('hidden');
        }
    }

    /**
     * 获取并渲染已批阅报告目录
     */
    async function fetchAndRenderGradedReports() {
        gradedLoadingEl.classList.remove('hidden');
        gradedListEl.innerHTML = '';
        try {
            const response = await apiRequest(`${API_BASE_URL}/api/graded-reports/`);
            if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);
            const directories = await response.json();
            createTreeView(directories, gradedListEl, false);
        } catch (error) {
            console.error('获取已批阅报告失败:', error);
            gradedListEl.innerHTML = `<p style="padding: 1rem; text-align: center; color: #ef4444;">无法加载目录列表。</p>`;
        } finally {
            gradedLoadingEl.classList.add('hidden');
        }
    }

    /**
     * 获取并设置当前的评分标准
     */
    async function fetchAndSetCriteria() {
        try {
            const response = await apiRequest(`${API_BASE_URL}/api/criteria`);
            if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);
            const data = await response.json();
            criteriaInputEl.value = data.criteria;
            criteriaPreviewContentEl.innerHTML = marked.parse(data.criteria);
            document.getElementById('min-score').value = data.min_score;
            document.getElementById('max-score').value = data.max_score;
        } catch (error) {
            console.error('获取评分标准失败:', error);
        }
    }

    /**
     * 提交评分标准
     */
    async function handleCriteriaSubmit(event) {
        event.preventDefault();
        const criteria = criteriaInputEl.value;
        criteriaStatusEl.textContent = '保存中...';
        criteriaStatusEl.className = 'status-message';

        try {
            const response = await apiRequest(`${API_BASE_URL}/api/criteria`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ criteria }),
            });
            if (!response.ok) throw new Error('保存失败');
            const data = await response.json();
            criteriaStatusEl.textContent = data.message;
            criteriaStatusEl.classList.add('success');
            showToast('评分标准保存成功', 'success');
        } catch (error) {
            criteriaStatusEl.textContent = error.message;
            criteriaStatusEl.classList.add('error');
            showToast('保存失败: ' + error.message, 'error');
        } finally {
            setTimeout(() => {
                criteriaStatusEl.textContent = '';
                criteriaStatusEl.className = 'status-message';
            }, 3000);
        }
    }

    /**
     * 恢复默认评分标准
     */
    async function handleCriteriaReset() {
        if (!confirm('确定要恢复默认评分标准吗？当前修改将丢失。')) {
            return;
        }

        criteriaStatusEl.textContent = '恢复中...';
        criteriaStatusEl.className = 'status-message';

        try {
            const response = await fetch(`${API_BASE_URL}/api/criteria/reset`, {
                method: 'POST',
            });
            if (!response.ok) throw new Error('恢复失败');
            const data = await response.json();
            criteriaStatusEl.textContent = data.message;
            criteriaStatusEl.classList.add('success');
            
            const getResponse = await apiRequest(`${API_BASE_URL}/api/criteria`);
            if (getResponse.ok) {
                const getData = await getResponse.json();
                criteriaInputEl.value = getData.criteria;
                criteriaPreviewContentEl.innerHTML = marked.parse(getData.criteria);
            }
            showToast('已恢复默认评分标准', 'success');
        } catch (error) {
            criteriaStatusEl.textContent = error.message;
            criteriaStatusEl.classList.add('error');
            showToast('恢复失败: ' + error.message, 'error');
        } finally {
            setTimeout(() => {
                criteriaStatusEl.textContent = '';
                criteriaStatusEl.className = 'status-message';
            }, 3000);
        }
    }

    /**
     * 保存用户配置（评分标准和分数范围）
     */
    async function handleSaveConfig() {
        const criteria = criteriaInputEl.value;
        const minScore = document.getElementById('min-score').value;
        const maxScore = document.getElementById('max-score').value;

        if (parseInt(minScore) >= parseInt(maxScore)) {
            showToast('最低分必须小于最高分', 'warning');
            return;
        }

        criteriaStatusEl.textContent = '保存配置中...';
        criteriaStatusEl.className = 'status-message';

        try {
            const response = await apiRequest(`${API_BASE_URL}/api/criteria`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ 
                    criteria,
                    min_score: parseInt(minScore),
                    max_score: parseInt(maxScore)
                }),
            });
            if (!response.ok) throw new Error('保存配置失败');
            const data = await response.json();
            criteriaStatusEl.textContent = data.message;
            criteriaStatusEl.classList.add('success');
            showToast('配置保存成功', 'success');
        } catch (error) {
            criteriaStatusEl.textContent = error.message;
            criteriaStatusEl.classList.add('error');
            showToast('保存失败: ' + error.message, 'error');
        } finally {
            setTimeout(() => {
                criteriaStatusEl.textContent = '';
                criteriaStatusEl.className = 'status-message';
            }, 3000);
        }
    }

    /**
     * 加载用户配置（评分标准和分数范围）
     */
    async function handleLoadConfig() {
        criteriaStatusEl.textContent = '加载配置中...';
        criteriaStatusEl.className = 'status-message';

        try {
            const response = await apiRequest(`${API_BASE_URL}/api/criteria`);
            if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);
            const data = await response.json();
            
            criteriaInputEl.value = data.criteria;
            criteriaPreviewContentEl.innerHTML = marked.parse(data.criteria);
            document.getElementById('min-score').value = data.min_score;
            document.getElementById('max-score').value = data.max_score;
            
            criteriaStatusEl.textContent = '配置加载成功';
            criteriaStatusEl.classList.add('success');
            showToast('配置加载成功', 'success');
        } catch (error) {
            console.error('加载配置失败:', error);
            criteriaStatusEl.textContent = error.message;
            criteriaStatusEl.classList.add('error');
            showToast('加载失败: ' + error.message, 'error');
        } finally {
            setTimeout(() => {
                criteriaStatusEl.textContent = '';
                criteriaStatusEl.className = 'status-message';
            }, 3000);
        }
    }

    /**
     * 处理文件上传（支持多文件：pdf/doc/docx/zip/7z/rar）
     */
    async function handleFileUpload() {
        const files = fileInput.files;
        if (!files || files.length === 0) return;

        const originalBtnText = uploadBtn.innerHTML;
        uploadBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> 上传中...';
        uploadBtn.disabled = true;

        let successCount = 0;
        let failCount = 0;
        const errors = [];

        try {
            for (const file of files) {
                const formData = new FormData();
                formData.append('files', file);

                try {
                    const response = await apiRequest(`${API_BASE_URL}/api/upload`, {
                        method: 'POST',
                        body: formData,
                    });

                    if (!response.ok) {
                        const errorData = await response.json();
                        throw new Error(errorData.detail || '上传失败');
                    }
                    successCount++;
                } catch (error) {
                    failCount++;
                    errors.push(`${file.name}: ${error.message}`);
                }
            }

            await fetchAndRenderStudentReports();

            if (successCount > 0) {
                showToast(`成功上传 ${successCount} 个文件`, 'success');
            }
            if (failCount > 0) {
                showToast(`成功 ${successCount} 个，失败 ${failCount} 个：${errors.join('；')}`, 'error');
            }
        } finally {
            uploadBtn.innerHTML = '<i class="fas fa-upload"></i> 上传';
            uploadBtn.disabled = false;
            fileInput.value = '';
        }
    }
    
    /**
     * 处理文件夹上传（整个目录作为一个待批阅目录，保留内部结构）
     */
    async function handleDirectoryUpload() {
        const files = dirInput.files;
        if (!files || files.length === 0) return;

        const supportedExts = new Set(['.pdf', '.doc', '.docx', '.zip', '.7z', '.rar']);
        const unsupported = [];
        for (const file of files) {
            const ext = '.' + (file.name.split('.').pop() || '').toLowerCase();
            if (!supportedExts.has(ext)) unsupported.push(file.webkitRelativePath || file.name);
        }
        if (unsupported.length > 0) {
            const shown = unsupported.slice(0, 5).join('、');
            const more = unsupported.length > 5 ? ` 等 ${unsupported.length} 个文件` : '';
            showToast(`文件夹含不支持的文件（仅支持 pdf/doc/docx/zip/7z/rar）：${shown}${more}`, 'error');
            dirInput.value = '';
            return;
        }

        uploadDirBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> 上传中...';
        uploadDirBtn.disabled = true;

        const formData = new FormData();
        for (const file of files) {
            formData.append('files', file);
            formData.append('rel_paths', file.webkitRelativePath || file.name);
        }

        try {
            const response = await apiRequest(`${API_BASE_URL}/api/upload`, {
                method: 'POST',
                body: formData,
            });

            if (!response.ok) {
                const errorData = await response.json();
                throw new Error(errorData.detail || '上传失败');
            }

            await fetchAndRenderStudentReports();
            showToast(`文件夹上传成功（${files.length} 个文件）`, 'success');
        } catch (error) {
            showToast('上传失败: ' + error.message, 'error');
        } finally {
            uploadDirBtn.innerHTML = '<i class="fas fa-folder-open"></i> 上传文件夹';
            uploadDirBtn.disabled = false;
            dirInput.value = '';
        }
    }
    
    function confirmTemplatePreview(preview) {
        templatePreviewList.innerHTML = '';
        preview.documents.forEach(documentPreview => {
            const item = document.createElement('article');
            item.className = 'template-preview-item';

            const title = document.createElement('h3');
            title.textContent = documentPreview.filename;
            item.appendChild(title);

            const type = document.createElement('p');
            const sourceLabel = {
                builtin: '项目内置模板',
                custom: '当前用户自定义标准',
                unsupported: '不支持的文件格式'
            }[documentPreview.template_source] || '未知';
            type.textContent =
                `所选标准：${documentPreview.report_type_name}；` +
                `模板来源：${sourceLabel}`;
            item.appendChild(type);

            if (documentPreview.criteria) {
                const details = document.createElement('details');
                const summary = document.createElement('summary');
                summary.textContent = '查看批阅模板';
                const templateText = document.createElement('pre');
                templateText.textContent = documentPreview.criteria;
                details.append(summary, templateText);
                item.appendChild(details);
            }
            templatePreviewList.appendChild(item);
        });

        templatePreviewModal.classList.remove('hidden');
        return new Promise(resolve => {
            const finish = confirmed => {
                templatePreviewModal.classList.add('hidden');
                templatePreviewConfirmBtn.removeEventListener('click', confirm);
                templatePreviewCancelBtn.removeEventListener('click', cancel);
                templatePreviewCloseBtn.removeEventListener('click', cancel);
                resolve(confirmed);
            };
            const confirm = () => finish(true);
            const cancel = () => finish(false);
            templatePreviewConfirmBtn.addEventListener('click', confirm);
            templatePreviewCancelBtn.addEventListener('click', cancel);
            templatePreviewCloseBtn.addEventListener('click', cancel);
        });
    }

    async function responseErrorMessage(response) {
        const responseText = await response.text();
        try {
            const errorData = JSON.parse(responseText);
            return errorData.detail || responseText;
        } catch {
            return responseText || `HTTP error! status: ${response.status}`;
        }
    }

    /**
     * 提交批阅任务
     */
    async function submitGrading() {
        if (!selectedDirectory) {
            showToast('请先在左侧选择一个要批阅的目录', 'warning');
            return;
        }
        const gradingDirectory = selectedDirectory;

        const minScore = document.getElementById('min-score').value;
        const maxScore = document.getElementById('max-score').value;
        
        if (parseInt(minScore) >= parseInt(maxScore)) {
            showToast('最低分必须小于最高分', 'warning');
            return;
        }

        const payload = {
            directory: gradingDirectory,
            add_markings: addMarkingsCheckbox.checked,
            ai_review: aiReviewCheckbox.checked,
            auto_grading: autoGradingCheckbox.checked,
            selected_model: document.getElementById('model-select').value,
            min_score: parseInt(minScore),
            max_score: parseInt(maxScore)
        };

        let progressPollTimer = null;
        let gradingStarted = false;
        submitGradingBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> 正在预览模板...';
        submitGradingBtn.disabled = true;
        try {
            if (payload.ai_review || payload.auto_grading) {
                const selectedCriteriaOption =
                    criteriaSelectEl.options[criteriaSelectEl.selectedIndex];
                if (!selectedCriteriaOption?.value) {
                    throw new Error('请先在“标准选择”中选择一个应用于整批报告的模板');
                }

                const previewResponse = await apiRequest(
                    `${API_BASE_URL}/api/annotate/preview`,
                    {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({
                            directory: gradingDirectory,
                            report_type: selectedCriteriaOption.dataset.reportType
                                || 'custom_active'
                        })
                    }
                );
                if (!previewResponse || !previewResponse.ok) {
                    throw new Error(
                        previewResponse
                            ? await responseErrorMessage(previewResponse)
                            : '登录状态已失效，请重新登录'
                    );
                }
                const preview = await previewResponse.json();
                if (!await confirmTemplatePreview(preview)) {
                    showToast('已取消批阅，未开始处理报告', 'info');
                    return;
                }
                payload.preview_token = preview.preview_token;
            }

            gradingStarted = true;
            resultsContainerEl.classList.remove('hidden');
            resultsTitleEl.innerHTML =
                `<i class="fas fa-chart-line"></i> 批阅结果: ${escapeHtml(gradingDirectory)}`;
            reportListEl.innerHTML = '';
            reportLoadingEl.classList.remove('hidden');
            gradingProgress.classList.remove('hidden');
            progressFill.style.width = '0%';
            progressText.textContent = '初始化...';
            submitGradingBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> 正在批阅...';
            gradingAbortController = new AbortController();

            let progressPollInFlight = false;
            const refreshGradingProgress = async () => {
                if (progressPollInFlight) return;
                progressPollInFlight = true;
                try {
                    const progressResponse = await apiRequest(
                        `${API_BASE_URL}/api/annotate/progress?directory=${encodeURIComponent(gradingDirectory)}`
                    );
                    if (!progressResponse || !progressResponse.ok) return;

                    const progress = await progressResponse.json();
                    if (progress.status === 'idle') return;

                    const total = Number(progress.total) || 0;
                    const completed = Number(progress.completed) || 0;
                    const pending = Number(progress.pending) || 0;
                    progressFill.style.width = total > 0
                        ? `${Math.min(100, (completed / total) * 100)}%`
                        : '0%';
                    progressText.textContent =
                        `已批阅 ${completed} 个，未批阅 ${pending} 个`;
                } catch (error) {
                    console.warn('获取批阅进度失败:', error);
                } finally {
                    progressPollInFlight = false;
                }
            };
            progressPollTimer = window.setInterval(refreshGradingProgress, 1000);
            refreshGradingProgress();

            const response = await apiRequest(`${API_BASE_URL}/api/annotate`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload),
                signal: gradingAbortController.signal
            });

            if (!response.ok) {
                throw new Error(await responseErrorMessage(response));
            }
            const result = await response.json();
            
            const finalProgress = result.progress;
            if (finalProgress) {
                progressFill.style.width = finalProgress.total > 0
                    ? `${Math.min(100, (finalProgress.completed / finalProgress.total) * 100)}%`
                    : '100%';
                progressText.textContent =
                    `批阅${finalProgress.status === 'cancelled' ? '已中止' : '完成'}：已批阅 ${finalProgress.completed} 个，未批阅 ${finalProgress.pending} 个`;
            } else {
                progressFill.style.width = '100%';
                progressText.textContent = '批阅完成';
            }
            
            renderReportResults(result.documents, gradingDirectory);
            
            await fetchAndRenderGradedReports();
            await fetchAndRenderStudentReports();

            showToast('批阅完成', 'success');

            setTimeout(() => {
                resultsContainerEl.classList.add('hidden');
            }, 5000);

        } catch (error) {
            if (!gradingStarted) {
                console.error('批阅模板预检失败:', error);
                showToast('模板预检失败: ' + error.message, 'error');
            } else if (error.name === 'AbortError') {
                console.log('批阅已被中止');
                progressText.textContent = '批阅已中止';
                reportListEl.innerHTML = `<p style="padding: 1rem; text-align: center; color: #f59e0b;">批阅已中止</p>`;
                showToast('批阅已中止', 'warning');
            } else {
                console.error('批阅时出错:', error);
                progressText.textContent = '批阅失败';
                reportListEl.innerHTML = `<p style="padding: 1rem; text-align: center; color: #ef4444;">批阅失败: ${error.message}</p>`;
                showToast('批阅失败: ' + error.message, 'error');
            }
        } finally {
            if (progressPollTimer !== null) {
                window.clearInterval(progressPollTimer);
            }
            if (gradingStarted) {
                reportLoadingEl.classList.add('hidden');
                setTimeout(() => {
                    gradingProgress.classList.add('hidden');
                }, 5000);
            }
            submitGradingBtn.innerHTML = '<i class="fas fa-play"></i> 开始批阅';
            submitGradingBtn.disabled = false;
            gradingAbortController = null;
        }
    }

    /**
     * 渲染报告评估结果
     */
    function renderReportResults(reports, directoryName = selectedDirectory) {
        reportListEl.innerHTML = '';
        if (!reports || reports.length === 0) {
            reportListEl.innerHTML = '<p style="padding: 1rem; text-align: center; color: #64748b;">目录中没有找到可处理的报告。</p>';
            return;
        }

        reports.forEach(report => {
            const isQualified = report.status === '合格';
            const safeSize = Number.isFinite(Number(report.size))
                ? Math.max(0, Number(report.size)) / 1024
                : 0;
            const card = document.createElement('div');
            card.className = `report-card ${isQualified ? 'qualified' : 'unqualified'}`;

            card.innerHTML = `
                <div class="report-card-header">
                    <h3>${escapeHtml(report.filename)}</h3>
                    <span class="score ${isQualified ? 'qualified' : 'unqualified'}">${escapeHtml(report.score)}分</span>
                </div>
                <div class="details">
                    <p><strong>状态:</strong> ${escapeHtml(report.status)}</p>
                    <p><strong>文件类型:</strong> ${escapeHtml(report.type)}</p>
                    ${report.report_type_name
                        ? `<p><strong>批阅模板:</strong> ${escapeHtml(report.report_type_name)}</p>`
                        : ''}
                    <p><strong>文件大小:</strong> ${safeSize.toFixed(2)} KB</p>
                </div>
                <div class="comments">
                    <strong>AI评语:</strong>
                    <p>${escapeHtml(report.comments || '无')}</p>
                </div>
                <div class="report-card-actions">
                    <button class="btn btn-outline btn-sm view-report-btn">
                        <i class="fas fa-eye"></i>
                        查看
                    </button>
                </div>
            `;
            const viewButton = card.querySelector('.view-report-btn');
            const reportUrl = new URL(
                `/graded_reports/${encodeURIComponent(directoryName)}/${encodeURIComponent(report.filename)}`,
                API_BASE_URL
            );
            viewButton.addEventListener('click', () => {
                window.open(reportUrl.href, '_blank', 'noopener,noreferrer');
            });
            reportListEl.appendChild(card);
        });
    }

    /**
     * 下载已批阅目录
     */
    async function downloadGradedDirectory(directoryName) {
        const button = document.querySelector(`.download-btn[data-download-dir="${directoryName}"]`);
        const originalText = button.innerHTML;
        button.innerHTML = '<i class="fas fa-spinner fa-spin"></i> 打包中...';
        button.disabled = true;

        try {
            const response = await apiRequest(`${API_BASE_URL}/api/download-graded?directory=${encodeURIComponent(directoryName)}`);
            
            if (!response.ok) {
                const responseText = await response.text();
                let errorMessage = responseText || `HTTP ${response.status}`;
                try {
                    const errorData = JSON.parse(responseText);
                    errorMessage = errorData.detail || errorMessage;
                } catch {
                    // Some server errors are plain text instead of JSON.
                }
                throw new Error(errorMessage);
            }

            const blob = await response.blob();
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.style.display = 'none';
            a.href = url;
            a.download = `${directoryName}_graded.zip`; 
            document.body.appendChild(a);
            a.click();
            window.URL.revokeObjectURL(url);
            document.body.removeChild(a);

            showToast('下载成功', 'success');

        } catch (error) {
            showToast('下载失败: ' + error.message, 'error');
        } finally {
            button.innerHTML = '<i class="fas fa-download"></i> 下载';
            button.disabled = false;
        }
    }

    /**
     * 删除待批阅报告目录
     */
    async function deleteReportDirectory(directoryName) {
        if (!confirm(`确定要删除目录 "${directoryName}" 吗？此操作不可撤销。`)) {
            return;
        }

        try {
            const response = await apiRequest(`${API_BASE_URL}/api/reports/${encodeURIComponent(directoryName)}`, {
                method: 'DELETE',
            });

            if (!response.ok) {
                const errorData = await response.json();
                throw new Error(errorData.detail || '删除失败');
            }

            await fetchAndRenderStudentReports();
            showToast(`目录 "${directoryName}" 已删除`, 'success');
        } catch (error) {
            console.error('删除待批阅报告目录失败:', error);
            showToast('删除失败: ' + error.message, 'error');
        }
    }

    /**
     * 删除当前用户的全部原始报告
     */
    async function deleteAllOriginalReports() {
        if (!confirm('确定要删除全部原始报告吗？此操作不可撤销。')) {
            return;
        }

        const originalHtml = deleteAllOriginalBtn.innerHTML;
        deleteAllOriginalBtn.disabled = true;
        deleteAllOriginalBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> 删除中';

        try {
            const response = await apiRequest(`${API_BASE_URL}/api/reports`, {
                method: 'DELETE'
            });

            if (!response || !response.ok) {
                const errorData = response ? await response.json() : {};
                throw new Error(errorData.detail || '删除失败');
            }

            const data = await response.json();
            selectedDirectory = null;
            await fetchAndRenderStudentReports();
            showToast(data.message || '全部原始报告已删除', 'success');
        } catch (error) {
            console.error('删除全部原始报告失败:', error);
            showToast('删除失败: ' + error.message, 'error');
        } finally {
            deleteAllOriginalBtn.disabled = false;
            deleteAllOriginalBtn.innerHTML = originalHtml;
        }
    }

    /**
     * 删除已批阅报告目录
     */
    async function deleteGradedDirectory(directoryName) {
        if (!confirm(`确定要删除目录 "${directoryName}" 吗？此操作不可撤销。`)) {
            return;
        }

        try {
            const response = await apiRequest(`${API_BASE_URL}/api/graded-reports/${encodeURIComponent(directoryName)}`, {
                method: 'DELETE',
            });

            if (!response.ok) {
                const errorData = await response.json();
                throw new Error(errorData.detail || '删除失败');
            }

            await fetchAndRenderGradedReports();
            showToast(`目录 "${directoryName}" 已删除`, 'success');
        } catch (error) {
            console.error('删除已批阅报告目录失败:', error);
            showToast('删除失败: ' + error.message, 'error');
        }
    }

    // --- 全局事件委托 ---
    document.body.addEventListener('click', (event) => {
        const target = event.target;
        const row = target.closest('.tree-row');

        // 全部删除原始报告（放在委托入口，避免不同加载时序导致监听未绑定）
        const deleteAllBtn = target.closest('#delete-all-original-btn');
        if (deleteAllBtn) {
            event.preventDefault();
            event.stopPropagation();
            deleteAllOriginalReports();
            return;
        }

        // 关闭结果弹窗
        if (target.classList.contains('close-modal')) {
            resultsContainerEl.classList.add('hidden');
        }

        // 点击左侧面板中的目录行
        const panelLeft = document.querySelector('.panel-left');
        if (panelLeft && panelLeft.contains(target) && row) {
            const li = row.parentElement;
            if (li.classList.contains('is-directory')) {
                li.classList.toggle('expanded');
                
                if (selectedDirectory !== li.dataset.directoryName) {
                    const currentSelected = panelLeft.querySelector('.selected');
                    if (currentSelected) {
                        currentSelected.classList.remove('selected');
                    }
                    li.classList.add('selected');
                    selectedDirectory = li.dataset.directoryName;
                } else {
                    li.classList.remove('selected');
                    selectedDirectory = null;
                }
            }
        }
        
        // 点击右侧面板中的目录行
        if (gradedListEl.contains(target) && row) {
            const li = row.parentElement;
            if (li.classList.contains('is-directory')) {
                li.classList.toggle('expanded');
            }
        }

        // 点击下载按钮
        if (target.classList.contains('download-btn') || target.closest('.download-btn')) {
            const btn = target.classList.contains('download-btn') ? target : target.closest('.download-btn');
            const dirName = btn.dataset.downloadDir;
            downloadGradedDirectory(dirName);
        }
        
        // 点击删除按钮（待批阅报告）
        if (target.classList.contains('delete-btn') || target.closest('.delete-btn')) {
            const btn = target.classList.contains('delete-btn') ? target : target.closest('.delete-btn');
            const dirName = btn.dataset.deleteDir;
            const deleteType = btn.dataset.deleteType;
            
            if (deleteType === 'student') {
                deleteReportDirectory(dirName);
            } else if (deleteType === 'graded') {
                deleteGradedDirectory(dirName);
            }
        }
    });

    // --- 独立事件监听 ---
    uploadBtn.addEventListener('click', () => fileInput.click());
    fileInput.addEventListener('change', handleFileUpload);
    uploadDirBtn.addEventListener('click', () => dirInput.click());
    dirInput.addEventListener('change', handleDirectoryUpload);
    criteriaFormEl.addEventListener('submit', handleCriteriaSubmit);
    document.getElementById('reset-criteria-btn').addEventListener('click', handleCriteriaReset);
    document.getElementById('save-config-btn').addEventListener('click', handleSaveConfig);
    document.getElementById('load-config-btn').addEventListener('click', handleLoadConfig);
    submitGradingBtn.addEventListener('click', submitGrading);
    
    // --- 批阅要求实时预览 ---
    criteriaInputEl.addEventListener('input', () => {
        const markdownText = criteriaInputEl.value;
        criteriaPreviewContentEl.innerHTML = marked.parse(markdownText);
    });

    // --- 标签切换功能 ---
    const tabButtons = document.querySelectorAll('.tab-btn');
    const tabPanels = document.querySelectorAll('.tab-panel');

    tabButtons.forEach(button => {
        button.addEventListener('click', (e) => {
            e.preventDefault();
            const tabId = button.getAttribute('data-tab');
            
            tabButtons.forEach(btn => btn.classList.remove('active'));
            tabPanels.forEach(panel => panel.classList.remove('active'));
            
            button.classList.add('active');
            const targetPanel = document.getElementById(`${tabId}-tab`);
            if (targetPanel) {
                targetPanel.classList.add('active');
            }
        });
    });

    // --- 批阅标准管理功能 ---

    const criteriaSelectEl = document.getElementById('criteria-select');
    const manageCriteriaBtn = document.getElementById('manage-criteria-btn');
    const criteriaManagerModal = document.getElementById('criteria-manager-modal');
    const criteriaListContainer = document.getElementById('criteria-list-container');
    const criteriaListEmpty = document.getElementById('criteria-list-empty');
    const addCriteriaBtn = document.getElementById('add-criteria-btn');
    const addFirstCriteriaBtn = document.getElementById('add-first-criteria-btn');
    const saveCriteriaBtn = document.getElementById('save-criteria-btn');
    const deleteCriteriaBtn = document.getElementById('delete-criteria-btn');
    const cancelCriteriaBtn = document.getElementById('cancel-criteria-btn');
    const editorTitle = document.getElementById('editor-title');

    const criteriaEditId = document.getElementById('criteria-edit-id');
    const criteriaEditName = document.getElementById('criteria-edit-name');
    const criteriaEditContent = document.getElementById('criteria-edit-content');
    const criteriaEditMin = document.getElementById('criteria-edit-min');
    const criteriaEditMax = document.getElementById('criteria-edit-max');

    async function fetchCriteriaList() {
        try {
            const response = await apiRequest(`${API_BASE_URL}/api/criteria/list`);
            if (!response.ok) throw new Error('获取标准列表失败');
            const data = await response.json();
            return data.data || [];
        } catch (error) {
            console.error('获取标准列表失败:', error);
            return [];
        }
    }

    async function populateCriteriaSelect() {
        let catalog;
        try {
            const response = await apiRequest(`${API_BASE_URL}/api/criteria/list`);
            if (!response.ok) throw new Error('获取标准列表失败');
            catalog = await response.json();
        } catch (error) {
            console.error('获取标准列表失败:', error);
            showToast('获取标准列表失败: ' + error.message, 'error');
            return;
        }

        const criteriaList = catalog.data || [];
        criteriaSelectEl.innerHTML = '<option value="" data-id="">选择批阅标准...</option>';
        
        criteriaList.forEach(criteria => {
            const option = document.createElement('option');
            option.value = criteria.name;
            option.dataset.id = criteria.id;
            option.dataset.kind = 'saved';
            option.dataset.reportType = criteria.report_type || 'custom_active';
            option.textContent = criteria.is_active ? `${criteria.name} (当前)` : criteria.name;
            if (criteria.is_active) {
                option.selected = true;
            }
            criteriaSelectEl.appendChild(option);
        });

        if (catalog.templates?.length) {
            const templateGroup = document.createElement('optgroup');
            templateGroup.label = '报告类型模板';
            catalog.templates.forEach(template => {
                const option = document.createElement('option');
                option.value = `template:${template.report_type}`;
                option.dataset.kind = 'template';
                option.dataset.reportType = template.report_type;
                option.textContent = template.name;
                templateGroup.appendChild(option);
            });
            criteriaSelectEl.appendChild(templateGroup);
        }
    }

    function renderCriteriaList(criteriaList) {
        if (criteriaList.length === 0) {
            criteriaListContainer.innerHTML = '';
            criteriaListEmpty.classList.remove('hidden');
            return;
        }
        
        criteriaListEmpty.classList.add('hidden');
        criteriaListContainer.innerHTML = '';
        
        criteriaList.forEach(criteria => {
            const item = document.createElement('div');
            item.className = `criteria-item ${criteria.is_active ? 'active' : ''}`;
            item.dataset.id = criteria.id;
            
            item.innerHTML = `
                <div class="criteria-item-header">
                    <span class="criteria-item-name">${criteria.name}</span>
                    <span class="criteria-item-status ${criteria.is_active ? '' : 'inactive'}">
                        ${criteria.is_active ? '当前使用' : '未使用'}
                    </span>
                </div>
                <div class="criteria-item-score">分数范围: ${criteria.min_score} - ${criteria.max_score}</div>
                <div class="criteria-item-time">更新: ${new Date(criteria.updated_at).toLocaleString()}</div>
            `;
            
            item.addEventListener('click', () => loadCriteriaForEdit(criteria.id));
            criteriaListContainer.appendChild(item);
        });
    }

    async function loadCriteriaForEdit(criteriaId) {
        try {
            const response = await apiRequest(`${API_BASE_URL}/api/criteria/${criteriaId}`);
            if (!response.ok) throw new Error('获取标准失败');
            const criteria = await response.json();
            
            criteriaEditId.value = criteria.id;
            criteriaEditName.value = criteria.name;
            criteriaEditContent.value = criteria.criteria;
            criteriaEditMin.value = criteria.min_score;
            criteriaEditMax.value = criteria.max_score;
            
            editorTitle.textContent = '编辑标准';
            deleteCriteriaBtn.classList.remove('hidden');
            
            document.querySelectorAll('.criteria-item').forEach(el => {
                el.classList.remove('active');
                if (parseInt(el.dataset.id) === criteria.id) {
                    el.classList.add('active');
                }
            });
        } catch (error) {
            console.error('加载标准失败:', error);
            showToast('加载标准失败: ' + error.message, 'error');
        }
    }

    function clearCriteriaForm() {
        criteriaEditId.value = '';
        criteriaEditName.value = '';
        criteriaEditContent.value = '';
        criteriaEditMin.value = 60;
        criteriaEditMax.value = 95;
        editorTitle.textContent = '新建标准';
        deleteCriteriaBtn.classList.add('hidden');
        document.querySelectorAll('.criteria-item').forEach(el => el.classList.remove('active'));
    }

    async function handleSaveCriteria() {
        const name = criteriaEditName.value.trim();
        const content = criteriaEditContent.value.trim();
        const minScore = parseInt(criteriaEditMin.value);
        const maxScore = parseInt(criteriaEditMax.value);
        
        if (!name) {
            showToast('请输入标准名称', 'warning');
            return;
        }
        if (!content) {
            showToast('请输入标准内容', 'warning');
            return;
        }
        if (minScore >= maxScore) {
            showToast('最低分必须小于最高分', 'warning');
            return;
        }

        const criteriaId = criteriaEditId.value;
        
        try {
            let response;
            if (criteriaId) {
                response = await apiRequest(`${API_BASE_URL}/api/criteria/${criteriaId}`, {
                    method: 'PUT',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ name, criteria: content, min_score: minScore, max_score: maxScore })
                });
            } else {
                response = await apiRequest(`${API_BASE_URL}/api/criteria/save`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ name, criteria: content, min_score: minScore, max_score: maxScore })
                });
            }
            
            if (!response.ok) throw new Error('保存失败');
            
            const data = await response.json();
            showToast(data.message, 'success');
            
            await refreshCriteriaManager();
            await populateCriteriaSelect();
        } catch (error) {
            console.error('保存标准失败:', error);
            showToast('保存失败: ' + error.message, 'error');
        }
    }

    async function handleDeleteCriteria() {
        const criteriaId = criteriaEditId.value;
        if (!criteriaId) return;
        
        if (!confirm('确定要删除这个标准吗？此操作不可撤销。')) {
            return;
        }

        try {
            const response = await apiRequest(`${API_BASE_URL}/api/criteria/${criteriaId}`, {
                method: 'DELETE'
            });
            
            if (!response.ok) throw new Error('删除失败');
            
            const data = await response.json();
            showToast(data.message, 'success');
            
            clearCriteriaForm();
            await refreshCriteriaManager();
            await populateCriteriaSelect();
        } catch (error) {
            console.error('删除标准失败:', error);
            showToast('删除失败: ' + error.message, 'error');
        }
    }

    async function handleActivateCriteria(criteriaId) {
        try {
            const response = await apiRequest(`${API_BASE_URL}/api/criteria/${criteriaId}/activate`, {
                method: 'POST'
            });
            
            if (!response.ok) throw new Error('激活失败');
            
            const data = await response.json();
            showToast(data.message, 'success');
            
            await refreshCriteriaManager();
            await populateCriteriaSelect();
            await fetchAndSetCriteria();
        } catch (error) {
            console.error('激活标准失败:', error);
            showToast('激活失败: ' + error.message, 'error');
        }
    }

    async function handleActivateBuiltinTemplate(reportType) {
        try {
            const response = await apiRequest(
                `${API_BASE_URL}/api/criteria/templates/${encodeURIComponent(reportType)}/activate`,
                { method: 'POST' }
            );
            if (!response.ok) throw new Error('激活模板失败');

            const data = await response.json();
            showToast(data.message, 'success');
            await refreshCriteriaManager();
            await populateCriteriaSelect();
            await fetchAndSetCriteria();
        } catch (error) {
            console.error('激活内置模板失败:', error);
            showToast('激活模板失败: ' + error.message, 'error');
        }
    }

    async function refreshCriteriaManager() {
        const criteriaList = await fetchCriteriaList();
        renderCriteriaList(criteriaList);
    }

    manageCriteriaBtn.addEventListener('click', async () => {
        criteriaManagerModal.classList.remove('hidden');
        await refreshCriteriaManager();
        clearCriteriaForm();
    });

    document.querySelector('#criteria-manager-modal .close-modal').addEventListener('click', () => {
        criteriaManagerModal.classList.add('hidden');
    });

    addCriteriaBtn.addEventListener('click', () => {
        clearCriteriaForm();
        criteriaEditContent.value = criteriaInputEl.value;
        criteriaEditMin.value = document.getElementById('min-score').value;
        criteriaEditMax.value = document.getElementById('max-score').value;
    });

    addFirstCriteriaBtn.addEventListener('click', () => {
        clearCriteriaForm();
        criteriaEditContent.value = criteriaInputEl.value;
        criteriaEditMin.value = document.getElementById('min-score').value;
        criteriaEditMax.value = document.getElementById('max-score').value;
    });

    saveCriteriaBtn.addEventListener('click', handleSaveCriteria);
    deleteCriteriaBtn.addEventListener('click', handleDeleteCriteria);
    cancelCriteriaBtn.addEventListener('click', clearCriteriaForm);

    criteriaSelectEl.addEventListener('change', async () => {
        const selectedOption = criteriaSelectEl.options[criteriaSelectEl.selectedIndex];
        if (selectedOption.dataset.kind === 'template') {
            submitGradingBtn.disabled = true;
            try {
                await handleActivateBuiltinTemplate(selectedOption.dataset.reportType);
            } finally {
                submitGradingBtn.disabled = false;
            }
        } else if (selectedOption.dataset.id) {
            const criteriaId = selectedOption.dataset.id;
            submitGradingBtn.disabled = true;
            try {
                await handleActivateCriteria(criteriaId);
            } finally {
                submitGradingBtn.disabled = false;
            }
        }
    });

    // --- 初始加载 ---
    fetchAndRenderStudentReports();
    fetchAndRenderGradedReports();
    fetchAndSetCriteria();
    populateCriteriaSelect();
});