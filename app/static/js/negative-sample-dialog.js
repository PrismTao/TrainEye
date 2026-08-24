// ========================================================================
// 负样本集（LaMa 抹除）— 入口按钮 + 参数弹窗 + 单张预览 + 批量进度轮询
// 依赖：negative-sample.js（NegativeSampleShared）、main.js（authenticatedFetch/showAlert）
// 模板：index.html 的 #negative-sample-template
// ========================================================================

(function () {
    'use strict';

    const shared = window.NegativeSampleShared || {};
    const api = shared.api || (() => (typeof API_URL !== 'undefined' ? API_URL : '/api'));
    const esc = shared.escapeHtml || (s => String(s === null || s === undefined ? '' : s));
    const fillDevices = shared.populateDeviceOptions || (async () => {});

    const POLL_INTERVAL_MS = 3000;

    class NegativeSampleManager {
        constructor() {
            this.pollTimer = null;
            this.currentProject = null;      // {id, name, classes}
            this.configured = null;          // GET /check 结果缓存
            this.projectMap = {};            // id -> project
            this.initEventListeners();
        }

        // ------------------------------------------------------------
        // 事件绑定：入口按钮注入 + 委托点击 + 弹窗内控件绑定
        // ------------------------------------------------------------
        initEventListeners() {
            // 委托点击：入口按钮（动态注入到项目列表操作区）
            document.addEventListener('click', (e) => {
                const btn = e.target && e.target.closest ? e.target.closest('.negative-sample-btn') : null;
                if (btn && !btn.disabled) {
                    e.preventDefault();
                    this.showModal(btn.dataset.projectId);
                }
            });

            // 项目列表出现时注入入口按钮；弹窗出现时绑定内部控件
            const observer = new MutationObserver(() => {
                const tbody = document.getElementById('annotation-projects-table-body');
                if (tbody) this.injectButtons(tbody);
                this.bindDialogControls();
            });
            observer.observe(document.body, { childList: true, subtree: true });
        }

        bindDialogControls() {
            const previewBtn = document.getElementById('negative-sample-preview-btn');
            if (previewBtn && !previewBtn.dataset.bound) {
                previewBtn.dataset.bound = '1';
                previewBtn.addEventListener('click', () => this.preview());
            }
            const startBtn = document.getElementById('negative-sample-start-btn');
            if (startBtn && !startBtn.dataset.bound) {
                startBtn.dataset.bound = '1';
                startBtn.addEventListener('click', () => this.startBatch());
            }
            const deviceSelect = document.getElementById('negative-sample-device');
            if (deviceSelect && !deviceSelect.dataset.bound) {
                deviceSelect.dataset.bound = '1';
                fillDevices(deviceSelect, document.getElementById('negative-sample-device-hint'));
            }
        }

        // ------------------------------------------------------------
        // 入口按钮注入（不改 online-annotation.js 的行渲染逻辑）
        // ------------------------------------------------------------
        async injectButtons(tbody) {
            const rows = tbody.querySelectorAll('tr');
            if (rows.length === 0) return;
            // 还没有任何行渲染出操作区时直接返回，等下一次 mutation
            const pending = Array.prototype.filter.call(rows, row => {
                const link = row.querySelector('a[href*="project_id="]');
                return link && !row.querySelector('.negative-sample-btn');
            });
            if (pending.length === 0) return;

            await this.ensureProjectMap();
            await this.ensureConfigChecked();

            pending.forEach(row => {
                if (row.querySelector('.negative-sample-btn')) return;
                const link = row.querySelector('a[href*="project_id="]');
                if (!link) return;
                const m = /project_id=([0-9a-fA-F-]+)/.exec(link.getAttribute('href') || '');
                if (!m) return;
                const projectId = m[1];
                const project = this.projectMap[projectId];
                // 仅实例分割项目提供该功能
                if (!project || project.project_type !== 'segmentation') return;

                const btn = document.createElement('button');
                btn.type = 'button';
                btn.className = 'btn btn-sm btn-outline-primary negative-sample-btn';
                btn.dataset.projectId = projectId;
                btn.textContent = '生成负样本集';
                if (this.configured && this.configured.configured === false) {
                    btn.disabled = true;
                    btn.classList.add('disabled');
                    btn.title = '请先在设置页配置 LaMa 权重';
                    btn.setAttribute('aria-disabled', 'true');
                }
                const container = link.parentNode;
                if (container) container.appendChild(btn);
            });
        }

        async ensureProjectMap() {
            if (this._projectMapLoading) return this._projectMapLoading;
            this._projectMapLoading = (async () => {
                try {
                    const resp = await authenticatedFetch(`${api()}/annotation/projects/`);
                    const data = await resp.json();
                    const list = Array.isArray(data) ? data : (data.projects || []);
                    const map = {};
                    list.forEach(p => { map[String(p.id)] = p; });
                    this.projectMap = map;
                } catch (err) {
                    console.error('[NegativeSample] 加载项目列表失败', err);
                } finally {
                    this._projectMapLoading = null;
                }
            })();
            return this._projectMapLoading;
        }

        async ensureConfigChecked(force) {
            if (this.configured && !force) return this.configured;
            try {
                const resp = await authenticatedFetch(`${api()}/negative-sample/check`);
                this.configured = await resp.json();
            } catch (err) {
                this.configured = { configured: false, message: '配置检查失败：' + err.message };
            }
            return this.configured;
        }

        // ------------------------------------------------------------
        // 弹窗
        // ------------------------------------------------------------
        async showModal(projectId) {
            const check = await this.ensureConfigChecked(true);
            if (!check || check.configured === false) {
                showAlert('请先在设置页配置 LaMa 权重', 'warning');
                return;
            }
            await this.ensureProjectMap();
            const project = this.projectMap[String(projectId)];
            if (!project) {
                showAlert('未找到该标注项目', 'danger');
                return;
            }
            if (project.project_type !== 'segmentation') {
                showAlert('负样本集仅支持实例分割项目', 'warning');
                return;
            }
            this.currentProject = project;

            const template = document.getElementById('negative-sample-template');
            if (!template) {
                console.error('negative-sample-template not found');
                showAlert('负样本集弹窗模板缺失', 'danger');
                return;
            }

            const modalEl = document.getElementById('mainModal');
            const modalTitle = modalEl.querySelector('.modal-title');
            const modalBody = modalEl.querySelector('.modal-body');
            const modalSubmit = document.getElementById('modalSubmit');
            const modalFooter = modalSubmit ? modalSubmit.closest('.modal-footer') : null;
            const modalDialog = modalEl.querySelector('.modal-dialog');

            if (modalTitle) modalTitle.textContent = `生成负样本集 - ${project.name}`;
            modalBody.innerHTML = template.innerHTML;
            if (modalFooter) modalFooter.style.display = 'none';
            const widened = modalDialog && !modalDialog.classList.contains('modal-lg');
            if (widened) modalDialog.classList.add('modal-lg');

            const bsModal = bootstrap.Modal.getOrCreateInstance(modalEl);
            const onHidden = () => {
                if (modalFooter) modalFooter.style.display = '';
                if (widened && modalDialog) modalDialog.classList.remove('modal-lg');
                this.stopPolling();   // 关闭弹窗必须清掉轮询
                modalEl.removeEventListener('hidden.bs.modal', onHidden);
            };
            modalEl.addEventListener('hidden.bs.modal', onHidden);

            this.renderClassCheckboxes(project.classes || []);
            this.bindDialogControls();

            const nameInput = document.getElementById('negative-sample-dataset-name');
            if (nameInput) nameInput.value = `${project.name}_负样本`;

            bsModal.show();
        }

        renderClassCheckboxes(classes) {
            const wrap = document.getElementById('negative-sample-class-list');
            if (!wrap) return;
            wrap.innerHTML = '';
            if (classes.length === 0) {
                wrap.innerHTML = '<div class="text-secondary">该项目没有类别</div>';
                return;
            }
            classes.forEach((cls, idx) => {
                const col = document.createElement('div');
                col.className = 'col-md-4 col-sm-6';
                const check = document.createElement('div');
                check.className = 'form-check';
                const input = document.createElement('input');
                input.className = 'form-check-input negative-sample-class-check';
                input.type = 'checkbox';
                input.value = String(idx);
                input.id = `negative-sample-class-${idx}`;
                const label = document.createElement('label');
                label.className = 'form-check-label';
                label.setAttribute('for', input.id);
                label.textContent = `${idx}: ${cls}`;
                check.appendChild(input);
                check.appendChild(label);
                col.appendChild(check);
                wrap.appendChild(col);
            });
        }

        collectClassIds() {
            const checks = document.querySelectorAll('.negative-sample-class-check:checked');
            return Array.prototype.map.call(checks, c => parseInt(c.value, 10));
        }

        readParams() {
            const kernelEl = document.getElementById('negative-sample-dilate');
            const deviceEl = document.getElementById('negative-sample-device');
            const kernel = parseInt(kernelEl && kernelEl.value, 10);
            return {
                dilate_kernel_size: (isNaN(kernel) || kernel <= 0) ? 15 : kernel,
                device: (deviceEl && deviceEl.value) || 'auto'
            };
        }

        // ------------------------------------------------------------
        // 单张预览（批量前的闸门）
        // ------------------------------------------------------------
        async preview() {
            const classIds = this.collectClassIds();
            if (classIds.length === 0) {
                showAlert('请至少选择一个要抹除的类别', 'warning');
                return;
            }
            const btn = document.getElementById('negative-sample-preview-btn');
            const originalHtml = btn ? btn.innerHTML : '';
            if (btn) {
                btn.disabled = true;
                btn.innerHTML = '<i class="bi bi-arrow-clockwise rotating-icon"></i> 预览中（CPU 可能需 3-30 秒）...';
            }
            this.setPreviewMessage('正在查找一张已标注的图片...', 'info');

            try {
                const imageId = await this.pickAnnotatedImageId(classIds);
                if (!imageId) {
                    this.setPreviewMessage('该项目没有找到包含所选类别标注的图片', 'warning');
                    return;
                }
                const params = this.readParams();
                this.setPreviewMessage('正在调用 LaMa 修复，请稍候...', 'info');
                const resp = await authenticatedFetch(`${api()}/negative-sample/preview`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        image_id: imageId,
                        class_ids: classIds,
                        dilate_kernel_size: params.dilate_kernel_size,
                        device: params.device
                    })
                });
                const data = await resp.json();
                if (!resp.ok) throw new Error(data.detail || '预览失败');
                this.renderPreview(data);
                this.setPreviewMessage('', null);
            } catch (err) {
                this.setPreviewMessage('预览失败：' + err.message, 'danger');
                showAlert('预览失败：' + err.message, 'danger');
            } finally {
                if (btn) {
                    btn.disabled = false;
                    btn.innerHTML = originalHtml || '预览单张';
                }
            }
        }

        // 取一张含所选类别标注的图片 id（复用既有的项目图片列表接口）
        async pickAnnotatedImageId(classIds) {
            const wanted = {};
            classIds.forEach(id => { wanted[id] = true; });
            const limits = [200, 10000];
            for (let i = 0; i < limits.length; i++) {
                const resp = await authenticatedFetch(
                    `${api()}/annotation/projects/${this.currentProject.id}/images?limit=${limits[i]}`
                );
                if (!resp.ok) throw new Error('获取项目图片列表失败');
                const images = await resp.json();
                const list = Array.isArray(images) ? images : [];
                // 优先：标注里含所选类别
                const exact = list.find(img =>
                    Array.isArray(img.annotations) &&
                    img.annotations.some(a => wanted[a.class_id])
                );
                if (exact) return exact.id;
                // 兜底：任意有标注的图（最后一轮才用）
                if (i === limits.length - 1) {
                    const any = list.find(img => Array.isArray(img.annotations) && img.annotations.length > 0);
                    return any ? any.id : null;
                }
            }
            return null;
        }

        renderPreview(data) {
            const card = document.getElementById('negative-sample-preview-card');
            const maskImg = document.getElementById('negative-sample-preview-mask');
            const resultImg = document.getElementById('negative-sample-preview-result');
            const meta = document.getElementById('negative-sample-preview-meta');

            if (card) card.classList.remove('d-none');
            // mask 是 PNG，result 是 JPEG —— MIME 必须分开写
            if (maskImg && data.mask_base64) maskImg.src = 'data:image/png;base64,' + data.mask_base64;
            if (resultImg && data.result_base64) resultImg.src = 'data:image/jpeg;base64,' + data.result_base64;

            if (meta) {
                const size = data.image_size || {};
                const ratio = (typeof data.mask_pixel_ratio === 'number')
                    ? (data.mask_pixel_ratio * 100).toFixed(2) + '%'
                    : '-';
                meta.innerHTML = `
                    <div class="row g-2">
                        <div class="col-md-4"><span class="text-secondary">图片：</span>${esc(data.image_name || '-')}</div>
                        <div class="col-md-4"><span class="text-secondary">尺寸：</span>${esc(size.width || '-')} x ${esc(size.height || '-')}</div>
                        <div class="col-md-4"><span class="text-secondary">Mask 占比：</span>${esc(ratio)}</div>
                        <div class="col-md-4"><span class="text-secondary">抹除实例数：</span>${esc(data.instances_erased)}</div>
                        <div class="col-md-4"><span class="text-secondary">耗时：</span>${esc(data.elapsed_seconds)} 秒</div>
                        <div class="col-md-4"><span class="text-secondary">设备：</span>${esc(data.device || '-')}</div>
                    </div>
                `;
            }
            this._previewed = true;
        }

        setPreviewMessage(message, type) {
            const el = document.getElementById('negative-sample-preview-status');
            if (!el) return;
            if (!message) {
                el.textContent = '';
                el.className = 'mb-0';
                el.style.display = 'none';
                return;
            }
            el.textContent = message;
            el.className = `alert alert-${type || 'info'} mb-0 py-2`;
            el.style.display = 'block';
        }

        // ------------------------------------------------------------
        // 批量生成 + 3 秒轮询
        // ------------------------------------------------------------
        async startBatch() {
            const classIds = this.collectClassIds();
            if (classIds.length === 0) {
                showAlert('请至少选择一个要抹除的类别', 'warning');
                return;
            }
            const nameInput = document.getElementById('negative-sample-dataset-name');
            const datasetName = nameInput ? (nameInput.value || '').trim() : '';
            if (!datasetName) {
                showAlert('数据集名称不能为空', 'warning');
                if (nameInput) nameInput.focus();
                return;
            }
            const descInput = document.getElementById('negative-sample-dataset-desc');
            const modeEl = document.querySelector('input[name="negative-sample-erase-mode"]:checked');
            const limitEl = document.getElementById('negative-sample-limit');
            const limitRaw = limitEl ? parseInt(limitEl.value, 10) : NaN;
            const params = this.readParams();

            const payload = {
                class_ids: classIds,
                dataset_name: datasetName,
                dataset_description: descInput ? (descInput.value || '').trim() : '',
                erase_mode: modeEl ? modeEl.value : 'full',
                dilate_kernel_size: params.dilate_kernel_size,
                device: params.device,
                limit: (isNaN(limitRaw) || limitRaw <= 0) ? null : limitRaw,
                overwrite: false
            };

            const startBtn = document.getElementById('negative-sample-start-btn');
            if (startBtn) {
                startBtn.disabled = true;
                startBtn.innerHTML = '<i class="bi bi-arrow-clockwise rotating-icon"></i> 启动中...';
            }

            try {
                let resp = await authenticatedFetch(
                    `${api()}/negative-sample/projects/${this.currentProject.id}/generate-negatives`,
                    {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify(payload)
                    }
                );
                let data = await resp.json().catch(() => ({}));

                // 409 有两种：任务进行中（接上轮询）/ 数据集重名（询问是否覆盖重建）
                if (resp.status === 409) {
                    const detail = String(data.detail || '');
                    if (detail.indexOf('已有负样本生成任务') !== -1) {
                        showAlert(detail, 'warning');
                        this.pendingDatasetName = datasetName;
                        this.startPolling();
                        return;
                    }
                    const agreed = await showConfirm(
                        `${detail}\n\n覆盖重建会删除旧数据集及其图片，此操作不可恢复。是否继续？`,
                        '数据集名称重复'
                    );
                    if (!agreed) {
                        if (startBtn) {
                            startBtn.disabled = false;
                            startBtn.innerHTML = '<i class="bi bi-play-circle"></i> 开始批量生成';
                        }
                        return;
                    }
                    payload.overwrite = true;
                    resp = await authenticatedFetch(
                        `${api()}/negative-sample/projects/${this.currentProject.id}/generate-negatives`,
                        {
                            method: 'POST',
                            headers: { 'Content-Type': 'application/json' },
                            body: JSON.stringify(payload)
                        }
                    );
                    data = await resp.json().catch(() => ({}));
                }
                if (!resp.ok) throw new Error(data.detail || '启动失败');

                showAlert('负样本生成任务已启动', 'success');
                this.pendingDatasetName = datasetName;
                const progressCard = document.getElementById('negative-sample-progress-card');
                if (progressCard) progressCard.classList.remove('d-none');
                if (startBtn) startBtn.innerHTML = '<i class="bi bi-hourglass-split"></i> 任务进行中...';
                this.startPolling();
            } catch (err) {
                showAlert('启动失败：' + err.message, 'danger');
                if (startBtn) {
                    startBtn.disabled = false;
                    startBtn.innerHTML = '<i class="bi bi-play-circle"></i> 开始批量生成';
                }
            }
        }

        startPolling() {
            this.stopPolling();
            const progressCard = document.getElementById('negative-sample-progress-card');
            if (progressCard) progressCard.classList.remove('d-none');
            this.pollTimer = setInterval(() => this.pollProgress(), POLL_INTERVAL_MS);
            this.pollProgress();
        }

        stopPolling() {
            if (this.pollTimer) {
                clearInterval(this.pollTimer);
                this.pollTimer = null;
            }
        }

        async pollProgress() {
            if (!this.currentProject) return;
            try {
                const resp = await authenticatedFetch(
                    `${api()}/negative-sample/projects/${this.currentProject.id}/generate-negatives-progress`
                );
                const data = await resp.json();
                this.renderProgress(data);
                if (data.status === 'completed' || data.status === 'failed') {
                    this.stopPolling();                       // 完成/失败必须停轮询
                    this.restoreStartBtn();
                    if (data.status === 'completed') {
                        this.showCompletion(data);
                    } else {
                        showAlert('负样本生成失败：' + (data.error || '未知错误'), 'danger', 8000);
                    }
                }
            } catch (err) {
                console.error('[NegativeSample] 轮询进度失败', err);
            }
        }

        restoreStartBtn() {
            const startBtn = document.getElementById('negative-sample-start-btn');
            if (startBtn) {
                startBtn.disabled = false;
                startBtn.innerHTML = '<i class="bi bi-play-circle"></i> 开始批量生成';
            }
        }

        renderProgress(data) {
            const total = data.total || 0;
            const done = data.done || 0;
            const failed = data.failed || 0;
            const skipped = data.skipped || 0;
            const percent = total > 0 ? Math.min(100, Math.round((done / total) * 100)) : 0;

            const bar = document.getElementById('negative-sample-progress-bar');
            if (bar) {
                bar.style.width = percent + '%';
                bar.textContent = percent + '%';
                if (data.status === 'completed' && failed > 0) {
                    bar.classList.remove('progress-bar-animated');
                    bar.classList.add('bg-warning');
                } else if (data.status === 'failed') {
                    bar.classList.remove('progress-bar-animated');
                    bar.classList.add('bg-danger');
                }
            }

            const statusMap = {
                running: '正在生成',
                completed: '已完成',
                failed: '已失败',
                not_found: '任务不存在'
            };
            const textEl = document.getElementById('negative-sample-progress-text');
            if (textEl) textEl.textContent = statusMap[data.status] || data.status || '-';

            const countsEl = document.getElementById('negative-sample-progress-counts');
            if (countsEl) {
                countsEl.textContent = `${done} / ${total}　失败 ${failed}　跳过 ${skipped}`;
            }

            const detailEl = document.getElementById('negative-sample-progress-detail');
            if (detailEl) {
                detailEl.innerHTML = `
                    <div class="row g-2">
                        <div class="col-md-6"><span class="text-secondary">当前图片：</span>${esc(data.current_image || '-')}</div>
                        <div class="col-md-2"><span class="text-secondary">设备：</span>${esc(data.device || '-')}</div>
                        <div class="col-md-2"><span class="text-secondary">已用：</span>${esc(this.formatSeconds(data.elapsed_seconds))}</div>
                        <div class="col-md-2"><span class="text-secondary">预计剩余：</span>${esc(this.formatSeconds(data.eta_seconds))}</div>
                    </div>
                `;
            }
        }

        formatSeconds(sec) {
            if (sec === null || sec === undefined || isNaN(sec)) return '-';
            const total = Math.max(0, Math.round(Number(sec)));
            const h = Math.floor(total / 3600);
            const m = Math.floor((total % 3600) / 60);
            const s = total % 60;
            if (h > 0) return `${h} 小时 ${m} 分`;
            if (m > 0) return `${m} 分 ${s} 秒`;
            return `${s} 秒`;
        }

        showCompletion(data) {
            const name = this.pendingDatasetName || '';
            showAlert(`负样本数据集已生成：${esc(name)}`, 'success', 8000);
            const doneEl = document.getElementById('negative-sample-done-notice');
            if (!doneEl) return;
            doneEl.classList.remove('d-none');
            doneEl.innerHTML = `
                <div class="alert alert-success mb-0" role="alert">
                    <div class="mb-2">负样本数据集已生成：<strong>${esc(name)}</strong></div>
                    <button type="button" class="btn btn-sm btn-success" id="negative-sample-goto-datasets">
                        <i class="bi bi-box-arrow-up-right"></i> 前往数据集管理页
                    </button>
                </div>
            `;
            const gotoBtn = document.getElementById('negative-sample-goto-datasets');
            if (gotoBtn) {
                gotoBtn.addEventListener('click', () => {
                    const modalEl = document.getElementById('mainModal');
                    if (modalEl) {
                        const inst = bootstrap.Modal.getInstance(modalEl);
                        if (inst) inst.hide();
                    }
                    if (typeof loadPage === 'function') loadPage('datasets');
                });
            }
        }
    }

    window.negativeSampleManager = new NegativeSampleManager();
})();
