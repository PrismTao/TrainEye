// ========================================================================
// 负样本集（LaMa 抹除）— 设置页配置卡片 + 共享工具
// 说明：本文件只负责「设置页的 LaMa 权重配置卡片」与公共工具函数；
//       参数弹窗 / 单张预览 / 批量进度轮询在 negative-sample-dialog.js。
// 所有请求统一走 main.js 的 authenticatedFetch（自动带 JWT + Content-Type）。
// ========================================================================

(function () {
    'use strict';

    // API 前缀：main.js 定义了全局 const API_URL = '/api'
    function nsApi() {
        return (typeof API_URL !== 'undefined') ? API_URL : '/api';
    }

    // HTML 转义（凡是要拼进 innerHTML 的服务端字符串都必须过一遍）
    function escapeHtml(s) {
        if (s === null || s === undefined) return '';
        return String(s)
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#39;');
    }

    // 设备下拉填充：复刻 BatchPreAnnotateManager.populateDeviceOptions()
    // （GET /api/sam3/available，解析 "Available on cuda:N"）
    async function populateDeviceOptions(deviceSelect, hint) {
        if (!deviceSelect) return;
        try {
            const resp = await authenticatedFetch(`${nsApi()}/sam3/available`, { method: 'GET' });
            const data = await resp.json();
            if (data && data.available && data.message) {
                const m = /cuda:(\d+)/.exec(data.message);
                if (m) {
                    for (let i = 0; i <= parseInt(m[1], 10); i++) {
                        if (i === 0) continue; // 0 已被 auto 占位
                        const opt = document.createElement('option');
                        opt.value = `cuda:${i}`;
                        opt.textContent = `CUDA ${i}`;
                        deviceSelect.appendChild(opt);
                    }
                    if (hint) hint.textContent = `检测到 GPU：${data.message}`;
                } else {
                    if (hint) hint.textContent = '当前环境为 CPU（LaMa 修复较慢，1280x720 约 2-3 秒/张）';
                }
            } else {
                if (hint) hint.textContent = '未检测到可用 GPU，将使用 CPU';
            }
        } catch (e) {
            if (hint) hint.textContent = '设备探测失败，默认自动';
        }
    }

    // 供 negative-sample-dialog.js 复用
    window.NegativeSampleShared = {
        api: nsApi,
        escapeHtml: escapeHtml,
        populateDeviceOptions: populateDeviceOptions
    };

    // ====================================================================
    // 设置页：LaMa 配置卡片
    // ====================================================================
    class NegativeSampleConfigManager {
        constructor() {
            this.initEventListeners();
        }

        initEventListeners() {
            // 设置页由 main.js loadPage() 注入 <template> 内容，
            // 这里用 MutationObserver 兜底（与 BatchPreAnnotateManager 同一套路），
            // 避免改动 main.js 的既有 loadPage/bindSettingsEvents。
            const observer = new MutationObserver(() => {
                const saveBtn = document.getElementById('lama-config-save');
                if (saveBtn && !saveBtn.dataset.bound) {
                    saveBtn.dataset.bound = '1';
                    saveBtn.addEventListener('click', () => this.saveConfig());
                    const deviceSelect = document.getElementById('lama-device');
                    const hint = document.getElementById('lama-device-hint');
                    populateDeviceOptions(deviceSelect, hint);
                    this.loadConfig();
                }
            });
            observer.observe(document.body, { childList: true, subtree: true });
        }

        setStatus(message, type) {
            const el = document.getElementById('lama-config-status');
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

        async loadConfig() {
            const pathInput = document.getElementById('lama-model-path');
            const kernelInput = document.getElementById('lama-dilate-kernel');
            const deviceSelect = document.getElementById('lama-device');
            if (!pathInput) return;
            try {
                const resp = await authenticatedFetch(`${nsApi()}/negative-sample/config`, { method: 'GET' });
                const data = await resp.json();
                if (!resp.ok) throw new Error(data.detail || '读取配置失败');
                pathInput.value = data.model_path || '';
                if (kernelInput) kernelInput.value = data.dilate_kernel_size || 15;
                if (deviceSelect && data.device) {
                    // 设备列表可能还没填充完，先记下期望值
                    this._pendingDevice = data.device;
                    this._applyPendingDevice(deviceSelect);
                }
                if (data.model_path) {
                    const when = data.last_updated ? `（更新于 ${data.last_updated}）` : '';
                    this.setStatus(`当前已配置 LaMa 权重${when}`, 'success');
                } else {
                    this.setStatus('尚未配置 LaMa 权重，负样本集功能不可用', 'warning');
                }
            } catch (err) {
                this.setStatus('读取 LaMa 配置失败：' + err.message, 'danger');
            }
        }

        _applyPendingDevice(deviceSelect) {
            if (!deviceSelect || !this._pendingDevice) return;
            const want = this._pendingDevice;
            const has = Array.prototype.some.call(deviceSelect.options, o => o.value === want);
            if (has) {
                deviceSelect.value = want;
            } else {
                // GPU 选项异步填充，稍后再试一次
                setTimeout(() => {
                    const hasNow = Array.prototype.some.call(deviceSelect.options, o => o.value === want);
                    if (hasNow) deviceSelect.value = want;
                }, 1200);
            }
        }

        async saveConfig() {
            const pathInput = document.getElementById('lama-model-path');
            const kernelInput = document.getElementById('lama-dilate-kernel');
            const deviceSelect = document.getElementById('lama-device');
            const saveBtn = document.getElementById('lama-config-save');
            if (!pathInput) return;

            const modelPath = (pathInput.value || '').trim();
            if (!modelPath) {
                showAlert('请填写 LaMa 权重文件路径', 'warning');
                return;
            }
            const kernel = parseInt(kernelInput && kernelInput.value, 10);
            const payload = {
                model_path: modelPath,
                dilate_kernel_size: (isNaN(kernel) || kernel <= 0) ? 15 : kernel,
                device: (deviceSelect && deviceSelect.value) || 'auto'
            };

            const originalHtml = saveBtn ? saveBtn.innerHTML : '';
            if (saveBtn) {
                saveBtn.disabled = true;
                saveBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-1"></span> 保存中...';
            }
            try {
                const resp = await authenticatedFetch(`${nsApi()}/negative-sample/config`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(payload)
                });
                const data = await resp.json();
                if (!resp.ok) throw new Error(data.detail || '保存失败');
                showAlert(data.message || 'LaMa 配置保存成功', 'success');
                this.setStatus('LaMa 配置已保存', 'success');
            } catch (err) {
                showAlert('保存 LaMa 配置失败：' + err.message, 'danger');
                this.setStatus('保存失败：' + err.message, 'danger');
            } finally {
                if (saveBtn) {
                    saveBtn.disabled = false;
                    saveBtn.innerHTML = originalHtml || '保存 LaMa 配置';
                }
            }
        }
    }

    window.negativeSampleConfigManager = new NegativeSampleConfigManager();
})();
