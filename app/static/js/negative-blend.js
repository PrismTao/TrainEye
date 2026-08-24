// ========================================================================
// 负样本掺入（blend）— 数据集管理页行内入口 + 掺入弹窗 + 台账展示 + 两步撤销
// 依赖：negative-sample.js（NegativeSampleShared）、main.js（authenticatedFetch/showAlert/showConfirm）
//
// 设计要点：
//  1. 只掺 train —— 空标签进 val 会使 mAP 恒为 0（后端强制，前端明示）
//  2. 原地追加 —— 省磁盘，靠台账 + 撤销保证可追溯
//  3. 撤销两步走 —— dry_run 预览清单 -> 用户确认 -> 真删
//  4. 实时占比 —— Ultralytics 建议 0-10%，超限黄字警告但不禁用
// ========================================================================

(function () {
    'use strict';

    const shared = window.NegativeSampleShared || {};
    const api = shared.api || (() => (typeof API_URL !== 'undefined' ? API_URL : '/api'));
    const esc = shared.escapeHtml || (s => String(s === null || s === undefined ? '' : s));

    // Ultralytics 官方建议的负样本占比上限
    const RECOMMENDED_MAX_PERCENT = 10;

    class NegativeBlendManager {
        constructor() {
            this.datasets = [];          // 全部数据集缓存
            this.target = null;          // 当前掺入目标
            this.candidates = [];        // 可选负样本集
            this.initEventListeners();
        }

        initEventListeners() {
            document.addEventListener('click', (e) => {
                if (!e.target || !e.target.closest) return;

                const blendBtn = e.target.closest('.blend-negative-btn');
                if (blendBtn && !blendBtn.disabled) {
                    e.preventDefault();
                    this.showBlendModal(blendBtn.dataset.id);
                    return;
                }

                const revertBtn = e.target.closest('.blend-revert-btn');
                if (revertBtn && !revertBtn.disabled) {
                    e.preventDefault();
                    this.revertBlend(revertBtn.dataset.blendId);
                }
            });

            // 数据集表格渲染完成后注入入口按钮
            const observer = new MutationObserver(() => {
                const tbody = document.getElementById('datasets-table-body');
                if (tbody) this.injectButtons(tbody);
            });
            observer.observe(document.body, { childList: true, subtree: true });
        }

        // ------------------------------------------------------------
        // 入口按钮注入：给每个非外部数据集加「掺入负样本」
        // ------------------------------------------------------------
        injectButtons(tbody) {
            const rows = tbody.querySelectorAll('tr');
            Array.prototype.forEach.call(rows, (row) => {
                const delBtn = row.querySelector('.delete-dataset');
                if (!delBtn) return;
                const group = delBtn.parentElement;
                if (!group || group.querySelector('.blend-negative-btn')) return;

                const datasetId = delBtn.getAttribute('data-id');
                if (!datasetId) return;

                // 负样本素材集不能作为掺入目标（它自己就是背景素材池），
                // dataset-manager.js 已为该行渲染「负样本」徽标，据此跳过注入
                if (row.querySelector('.badge.bg-purple')) return;

                const btn = document.createElement('button');
                btn.className = 'btn btn-sm btn-outline-secondary blend-negative-btn';
                btn.dataset.id = datasetId;
                btn.title = '按 0-10% 比例掺入负样本以降低误检（只掺训练集）';
                btn.textContent = '掺入负样本';
                group.insertBefore(btn, delBtn);
            });
        }

        async loadDatasets() {
            const resp = await authenticatedFetch(`${api()}/datasets/`);
            if (!resp.ok) throw new Error('加载数据集列表失败');
            this.datasets = await resp.json();
            return this.datasets;
        }

        // 负样本集判定：以后端 is_negative 标识为准（由生成流程写入，或存量数据按空标签回填）
        isNegativeCandidate(ds, target) {
            if (String(ds.id) === String(target.id)) return false;
            if (ds.is_external === true) return false;
            if (ds.is_negative !== true) return false;
            const cls = Array.isArray(ds.classes) ? ds.classes : [];
            const targetCls = Array.isArray(target.classes) ? target.classes : [];
            if (cls.length !== targetCls.length) return false;
            for (let i = 0; i < cls.length; i++) {
                if (String(cls[i]) !== String(targetCls[i])) return false;
            }
            return true;
        }

        // ------------------------------------------------------------
        // 掺入弹窗
        // ------------------------------------------------------------
        async showBlendModal(datasetId) {
            try {
                await this.loadDatasets();
            } catch (err) {
                showAlert('加载数据集失败：' + err.message, 'danger');
                return;
            }

            const target = this.datasets.find(d => String(d.id) === String(datasetId));
            if (!target) {
                showAlert('未找到目标数据集', 'danger');
                return;
            }
            if (target.is_external === true) {
                showAlert('外部数据集为引用式导入，掺入会改动原始目录，已禁止', 'warning');
                return;
            }
            if (target.is_negative === true) {
                showAlert('负样本素材集不能作为掺入目标，请选择含真实标注的正样本数据集', 'warning');
                return;
            }
            this.target = target;
            this.candidates = this.datasets.filter(d => this.isNegativeCandidate(d, target));

            const modal = this.buildModal();
            this.renderCandidates();
            await this.renderLedger(datasetId);
            modal.show();
        }

        buildModal() {
            let el = document.getElementById('negative-blend-modal');
            if (el) el.remove();

            const target = this.target;
            const trainCount = Number(target.train_count || 0);
            const wrapper = document.createElement('div');
            wrapper.innerHTML = `
<div class="modal modal-blur fade" id="negative-blend-modal" tabindex="-1">
  <div class="modal-dialog modal-lg modal-dialog-centered" role="document">
    <div class="modal-content">
      <div class="modal-header">
        <h5 class="modal-title">掺入负样本 — ${esc(target.name)}</h5>
        <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
      </div>
      <div class="modal-body">
        <div class="alert alert-info">
          <div class="d-flex">
            <div><i class="bi bi-info-circle me-2"></i></div>
            <div>
              负样本（background images）是<strong>无目标物</strong>的图片，掺入训练集可降低误检（FP）。
              Ultralytics 建议占比 <strong>0-10%</strong>（COCO 参考值 1%）。
              <div class="mt-1 text-muted small">
                只掺入 <strong>train</strong> 分片：负样本标签为空，进入 val 会使 mAP 恒为 0，
                且破坏与历史训练的可比性。
              </div>
            </div>
          </div>
        </div>

        <div class="mb-3">
          <label class="form-label">目标数据集</label>
          <div class="form-control-plaintext">
            ${esc(target.name)}
            <span class="text-muted small ms-2">
              train ${trainCount} / val ${Number(target.val_count || 0)} / test ${Number(target.test_count || 0)}
            </span>
          </div>
        </div>

        <div class="mb-3">
          <label class="form-label required">选择负样本集</label>
          <select class="form-select" id="negative-blend-source"></select>
          <div class="form-hint" id="negative-blend-source-hint"></div>
        </div>

        <div class="mb-3">
          <label class="form-label">掺入数量</label>
          <input type="number" class="form-control" id="negative-blend-count" min="1" placeholder="留空表示全部掺入">
          <div class="form-hint">留空掺入全部；填数字则按文件名顺序取前 N 张</div>
        </div>

        <div class="mb-3">
          <div class="card card-sm">
            <div class="card-body">
              <div class="d-flex justify-content-between align-items-center">
                <span>掺入后负样本占训练集</span>
                <span class="h3 mb-0" id="negative-blend-ratio">-</span>
              </div>
              <div class="progress progress-sm mt-2">
                <div class="progress-bar" id="negative-blend-ratio-bar" style="width:0%"></div>
              </div>
              <div class="mt-2 small" id="negative-blend-ratio-hint"></div>
            </div>
          </div>
        </div>

        <div class="alert alert-warning">
          <i class="bi bi-exclamation-triangle me-2"></i>
          掺入为<strong>原地追加</strong>，会直接修改该数据集。掺入后<strong>请勿再执行「分割数据集」</strong>
          —— 分割会把负样本随机打散进 val/test。如需分割，请先撤销掺入。
        </div>

        <hr>
        <h4 class="mb-2">掺入记录</h4>
        <div id="negative-blend-ledger"><div class="text-muted small">加载中…</div></div>
      </div>
      <div class="modal-footer">
        <button type="button" class="btn btn-link link-secondary" data-bs-dismiss="modal">取消</button>
        <button type="button" class="btn btn-primary" id="negative-blend-submit">开始掺入</button>
      </div>
    </div>
  </div>
</div>`;
            document.body.appendChild(wrapper.firstElementChild);
            el = document.getElementById('negative-blend-modal');

            const sourceSel = document.getElementById('negative-blend-source');
            const countInput = document.getElementById('negative-blend-count');
            sourceSel.addEventListener('change', () => this.updateRatio());
            countInput.addEventListener('input', () => this.updateRatio());
            document.getElementById('negative-blend-submit')
                .addEventListener('click', () => this.submitBlend());

            const modal = new bootstrap.Modal(el);
            el.addEventListener('hidden.bs.modal', () => {
                el.remove();
                if (typeof datasetManager !== 'undefined' && datasetManager.loadDatasets) {
                    datasetManager.loadDatasets();
                }
            });
            return modal;
        }

        renderCandidates() {
            const sel = document.getElementById('negative-blend-source');
            const hint = document.getElementById('negative-blend-source-hint');
            if (!sel) return;

            if (this.candidates.length === 0) {
                sel.innerHTML = '<option value="">无可用负样本集</option>';
                sel.disabled = true;
                hint.innerHTML = '<span class="text-danger">'
                    + '未找到与该数据集类别一致的负样本集。请先在「在线标注」页对实例分割项目使用「生成负样本集」。'
                    + '</span>';
                const submit = document.getElementById('negative-blend-submit');
                if (submit) submit.disabled = true;
                return;
            }

            sel.disabled = false;
            sel.innerHTML = this.candidates.map(d =>
                `<option value="${esc(d.id)}" data-count="${Number(d.train_count || d.image_count || 0)}">`
                + `${esc(d.name)}（${Number(d.train_count || d.image_count || 0)} 张）</option>`
            ).join('');
            hint.textContent = `找到 ${this.candidates.length} 个类别匹配的负样本集`;
            this.updateRatio();
        }

        updateRatio() {
            const sel = document.getElementById('negative-blend-source');
            const countInput = document.getElementById('negative-blend-count');
            const ratioEl = document.getElementById('negative-blend-ratio');
            const barEl = document.getElementById('negative-blend-ratio-bar');
            const hintEl = document.getElementById('negative-blend-ratio-hint');
            if (!sel || !ratioEl) return;

            const opt = sel.selectedOptions && sel.selectedOptions[0];
            const available = opt ? Number(opt.dataset.count || 0) : 0;
            const requested = parseInt(countInput.value, 10);
            const blendCount = (!isNaN(requested) && requested > 0)
                ? Math.min(requested, available)
                : available;

            const trainBefore = Number(this.target.train_count || 0);
            const trainAfter = trainBefore + blendCount;
            const percent = trainAfter > 0 ? (blendCount / trainAfter * 100) : 0;

            ratioEl.textContent = percent.toFixed(2) + '%';
            barEl.style.width = Math.min(100, percent) + '%';

            if (percent > RECOMMENDED_MAX_PERCENT) {
                ratioEl.className = 'h3 mb-0 text-warning';
                barEl.className = 'progress-bar bg-warning';
                hintEl.innerHTML = `<span class="text-warning">`
                    + `<i class="bi bi-exclamation-triangle me-1"></i>`
                    + `超过 Ultralytics 建议的 ${RECOMMENDED_MAX_PERCENT}% 上限，可能压低召回率。`
                    + `建议减少掺入数量至 ${Math.floor(trainBefore * RECOMMENDED_MAX_PERCENT / (100 - RECOMMENDED_MAX_PERCENT))} 张以内。`
                    + `</span>`;
            } else {
                ratioEl.className = 'h3 mb-0 text-success';
                barEl.className = 'progress-bar bg-success';
                hintEl.innerHTML = `<span class="text-muted">`
                    + `掺入 ${blendCount} 张 → 训练集 ${trainBefore} → ${trainAfter} 张，在建议区间内。`
                    + `</span>`;
            }
        }

        // ------------------------------------------------------------
        // 台账展示
        // ------------------------------------------------------------
        async renderLedger(datasetId) {
            const box = document.getElementById('negative-blend-ledger');
            if (!box) return;
            try {
                const resp = await authenticatedFetch(
                    `${api()}/negative-sample/blends?target_dataset_id=${encodeURIComponent(datasetId)}`
                );
                if (!resp.ok) throw new Error('加载掺入记录失败');
                const data = await resp.json();
                const blends = data.blends || [];
                if (blends.length === 0) {
                    box.innerHTML = '<div class="text-muted small">该数据集尚未掺入过负样本</div>';
                    return;
                }
                box.innerHTML = `
<div class="table-responsive">
  <table class="table table-sm table-vcenter">
    <thead><tr>
      <th>负样本集</th><th>张数</th><th>掺入时间</th><th>状态</th><th></th>
    </tr></thead>
    <tbody>
      ${blends.map(b => `
      <tr>
        <td>${esc(b.negative_dataset_name)}</td>
        <td>${Number(b.image_count || 0)}</td>
        <td class="text-muted small">${b.blended_at ? new Date(b.blended_at).toLocaleString() : '-'}</td>
        <td>${b.status === 'active'
            ? '<span class="badge bg-success">生效中</span>'
            : '<span class="badge bg-secondary">已撤销</span>'}</td>
        <td>${b.status === 'active'
            ? `<button class="btn btn-sm btn-outline-danger blend-revert-btn" data-blend-id="${esc(b.id)}">撤销</button>`
            : ''}</td>
      </tr>`).join('')}
    </tbody>
  </table>
</div>`;
            } catch (err) {
                box.innerHTML = `<div class="text-danger small">${esc(err.message)}</div>`;
            }
        }

        // ------------------------------------------------------------
        // 提交掺入
        // ------------------------------------------------------------
        async submitBlend() {
            const sel = document.getElementById('negative-blend-source');
            const countInput = document.getElementById('negative-blend-count');
            const submitBtn = document.getElementById('negative-blend-submit');
            const negativeId = sel ? sel.value : '';
            if (!negativeId) {
                showAlert('请选择负样本集', 'warning');
                return;
            }

            const requested = parseInt(countInput.value, 10);
            const payload = {
                target_dataset_id: String(this.target.id),
                negative_dataset_id: String(negativeId),
                count: (!isNaN(requested) && requested > 0) ? requested : null
            };

            const original = submitBtn.innerHTML;
            submitBtn.disabled = true;
            submitBtn.innerHTML = '<i class="bi bi-arrow-clockwise rotating-icon me-1"></i>掺入中…';
            try {
                const resp = await authenticatedFetch(`${api()}/negative-sample/blend`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(payload)
                });
                const data = await resp.json().catch(() => ({}));
                if (!resp.ok) {
                    throw new Error(data.detail || `掺入失败（HTTP ${resp.status}）`);
                }
                showAlert(data.message || '掺入成功', 'success');
                (data.warnings || []).forEach(w => showAlert(w, 'warning'));

                // 目标计数已变，刷新缓存后重绘占比与台账
                this.target.train_count = data.train_count;
                await this.renderLedger(String(this.target.id));
                this.updateRatio();
            } catch (err) {
                showAlert(err.message, 'danger');
            } finally {
                submitBtn.disabled = false;
                submitBtn.innerHTML = original;
            }
        }

        // ------------------------------------------------------------
        // 两步撤销：dry_run 预览 -> 确认 -> 真删
        // ------------------------------------------------------------
        async revertBlend(blendId) {
            let plan;
            try {
                const resp = await authenticatedFetch(
                    `${api()}/negative-sample/blend/${encodeURIComponent(blendId)}/revert`,
                    {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ dry_run: true })
                    }
                );
                plan = await resp.json().catch(() => ({}));
                if (!resp.ok) throw new Error(plan.detail || '获取撤销预览失败');
            } catch (err) {
                showAlert(err.message, 'danger');
                return;
            }

            let message = plan.summary || '将撤销该次掺入。';
            if (plan.stray_image_count > 0) {
                message += `\n\n注意：其中 ${plan.stray_image_count} 张已被「分割数据集」移动到 val/test，`
                    + `将按 _neg 后缀识别并一并删除。`;
            }
            message += '\n\n此操作不可恢复，确认继续？';

            const agreed = await showConfirm(message, '撤销掺入');
            if (!agreed) return;

            try {
                const resp = await authenticatedFetch(
                    `${api()}/negative-sample/blend/${encodeURIComponent(blendId)}/revert`,
                    {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ dry_run: false })
                    }
                );
                const data = await resp.json().catch(() => ({}));
                if (!resp.ok) throw new Error(data.detail || '撤销失败');

                showAlert(data.message || '撤销完成', 'success');
                if ((data.failed || []).length > 0) {
                    showAlert(`${data.failed.length} 个文件删除失败，请检查文件占用`, 'warning');
                }
                if (this.target) {
                    this.target.train_count = data.train_count;
                    await this.renderLedger(String(this.target.id));
                    this.updateRatio();
                }
            } catch (err) {
                showAlert(err.message, 'danger');
            }
        }
    }

    document.addEventListener('DOMContentLoaded', () => {
        window.negativeBlendManager = new NegativeBlendManager();
    });
})();
