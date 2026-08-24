// ========================================================================
// SAM3 分割模型配置 — 设置页卡片
//
// 自「在线标注」页迁移至此：模型权重配置属于系统级设置，
// 与 LaMa 权重配置并列，统一在设置页管理。
// 在线标注页只保留 SAM3 的「使用」（辅助分割/批量预标注），不再承载配置入口。
//
// 依赖：main.js（authenticatedFetch / showAlert / API_URL）
// 模板：index.html 设置页 #settings-template 内的「SAM3 分割模型配置」卡片
// 后端：GET /api/sam3/check_config、POST /api/sam3/save_config、POST /api/sam3/validate
//       （save_config 与 validate 均为 Form 表单，不是 JSON）
// ========================================================================

(function () {
    'use strict';

    function api() {
        return (typeof API_URL !== 'undefined') ? API_URL : '/api';
    }

    class Sam3SettingsManager {
        constructor() {
            this.initEventListeners();
        }

        initEventListeners() {
            // 设置页由 main.js loadPage() 注入 <template> 内容，
            // 用 MutationObserver 兜底绑定（与 negative-sample.js 的 LaMa 卡片同一套路），
            // 避免改动 main.js 既有的 loadPage/bindSettingsEvents。
            const observer = new MutationObserver(() => {
                const saveBtn = document.getElementById('sam3-settings-save');
                if (saveBtn && !saveBtn.dataset.bound) {
                    saveBtn.dataset.bound = '1';
                    saveBtn.addEventListener('click', () => this.saveConfig());

                    const validateBtn = document.getElementById('sam3-settings-validate');
                    if (validateBtn && !validateBtn.dataset.bound) {
                        validateBtn.dataset.bound = '1';
                        validateBtn.addEventListener('click', () => this.validateModel());
                    }
                    this.loadConfig();
                }
            });
            observer.observe(document.body, { childList: true, subtree: true });
        }

        setStatus(message, type) {
            const el = document.getElementById('sam3-settings-status');
            if (!el) return;
            el.textContent = message || '';
            if (!message) {
                el.className = 'mt-2';
                el.style.display = 'none';
                return;
            }
            el.className = `mt-2 alert alert-${type || 'info'} mb-0 py-2`;
            el.style.display = 'block';
        }

        setValidation(message, type) {
            const box = document.getElementById('sam3-settings-validation');
            if (!box) return;
            const msg = box.querySelector('.validation-message');
            if (!message) {
                box.style.display = 'none';
                return;
            }
            if (msg) msg.textContent = message;
            box.className = `alert alert-${type || 'info'}`;
            box.style.display = 'block';
        }

        async loadConfig() {
            const pathInput = document.getElementById('sam3-settings-model-path');
            const imgszInput = document.getElementById('sam3-settings-imgsz');
            const halfInput = document.getElementById('sam3-settings-half-precision');
            if (!pathInput) return;

            try {
                const resp = await authenticatedFetch(`${api()}/sam3/check_config`, { method: 'GET' });
                const data = await resp.json();
                const cfg = data.config || {};
                pathInput.value = cfg.model_path || '';
                if (imgszInput && cfg.imgsz) imgszInput.value = cfg.imgsz;
                if (halfInput) halfInput.checked = cfg.half_precision !== false;

                if (data.configured) {
                    const when = cfg.last_updated
                        ? `（更新于 ${new Date(cfg.last_updated).toLocaleString()}）`
                        : '';
                    this.setStatus(`当前已配置 SAM3 模型${when}`, 'success');
                } else {
                    this.setStatus(data.message || '尚未配置 SAM3 模型', 'warning');
                }
            } catch (e) {
                this.setStatus('读取 SAM3 配置失败：' + e.message, 'danger');
            }
        }

        async saveConfig() {
            const pathInput = document.getElementById('sam3-settings-model-path');
            const imgszInput = document.getElementById('sam3-settings-imgsz');
            const halfInput = document.getElementById('sam3-settings-half-precision');
            const btn = document.getElementById('sam3-settings-save');
            if (!pathInput) return;

            const modelPath = (pathInput.value || '').trim();
            if (!modelPath) {
                this.setStatus('请填写 SAM3 模型路径', 'warning');
                return;
            }

            // 后端 save_config 接收 Form 表单
            const form = new FormData();
            form.append('model_path', modelPath);
            form.append('imgsz', imgszInput ? (imgszInput.value || '1024') : '1024');
            form.append('half_precision', halfInput && halfInput.checked ? 'true' : 'false');

            const original = btn ? btn.innerHTML : '';
            if (btn) {
                btn.disabled = true;
                btn.innerHTML = '<i class="bi bi-arrow-clockwise rotating-icon me-1"></i>保存中…';
            }
            try {
                const resp = await authenticatedFetch(`${api()}/sam3/save_config`, {
                    method: 'POST',
                    body: form
                });
                const data = await resp.json().catch(() => ({}));
                if (!resp.ok) throw new Error(data.detail || `保存失败（HTTP ${resp.status}）`);
                this.setStatus(data.message || 'SAM3 配置保存成功', 'success');
                showAlert('SAM3 配置保存成功', 'success');
            } catch (e) {
                this.setStatus('保存失败：' + e.message, 'danger');
            } finally {
                if (btn) {
                    btn.disabled = false;
                    btn.innerHTML = original;
                }
            }
        }

        async validateModel() {
            const pathInput = document.getElementById('sam3-settings-model-path');
            const imgszInput = document.getElementById('sam3-settings-imgsz');
            const btn = document.getElementById('sam3-settings-validate');
            if (!pathInput) return;

            const modelPath = (pathInput.value || '').trim();
            if (!modelPath) {
                this.setValidation('请先填写 SAM3 模型路径', 'warning');
                return;
            }

            const form = new FormData();
            form.append('model_path', modelPath);
            form.append('imgsz', imgszInput ? (imgszInput.value || '1024') : '1024');

            const original = btn ? btn.innerHTML : '';
            if (btn) {
                btn.disabled = true;
                btn.innerHTML = '<i class="bi bi-arrow-clockwise rotating-icon me-1"></i>验证中…（首次加载模型较慢）';
            }
            this.setValidation('正在加载模型并试跑一次推理，请稍候…', 'info');
            try {
                const resp = await authenticatedFetch(`${api()}/sam3/validate`, {
                    method: 'POST',
                    body: form
                });
                const data = await resp.json().catch(() => ({}));
                if (!resp.ok) {
                    throw new Error(data.detail || `验证失败（HTTP ${resp.status}）`);
                }
                if (data.valid === false) {
                    this.setValidation(data.error || '模型验证未通过', 'danger');
                    return;
                }
                this.setValidation(data.message || '模型验证通过，可以正常推理', 'success');
            } catch (e) {
                this.setValidation('验证失败：' + e.message, 'danger');
            } finally {
                if (btn) {
                    btn.disabled = false;
                    btn.innerHTML = original;
                }
            }
        }
    }

    document.addEventListener('DOMContentLoaded', () => {
        window.sam3SettingsManager = new Sam3SettingsManager();
    });
})();
