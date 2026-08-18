// 训练管理模块
// 全局样式：弹窗头部固定 + 内容区隐藏原生滚动条
(function() {
    if (!document.getElementById('training-manager-modal-style')) {
        const style = document.createElement('style');
        style.id = 'training-manager-modal-style';
        style.textContent = `
.modal-scroll-area { scrollbar-width: none; -ms-overflow-style: none; }
.modal-scroll-area::-webkit-scrollbar { display: none; }
`;
        document.head.appendChild(style);
    }
})();

class TrainingManager {
    constructor() {
        // 训练管理相关属性
        this.trainingTasksRefreshInterval = null;
    }

    // 获取状态文本
    getStatusText(status) {
        switch (status) {
            case 'processing':
                return '处理中';
            case 'available':
                return '可用';
            case 'error':
                return '错误';
            case 'pending':
                return '未训练';
            case 'running':
                return '运行中';
            case 'training':
                return '训练中';
            case 'completed':
                return '已完成';
            case 'failed':
                return '失败';
            case 'cancelled':
                return '已取消';
            case 'active':
                return '进行中';
            case 'inactive':
                return '已完成';
            case 'downloading_model':
                return '下载模型中';
            default:
                return status;
        }
    }

    // 给 URL 追加 JWT token（用于 <img src> / <a href> 等无法走 fetch 的场景）
    // auth-utils.js 未被 index.html 加载，main.js 也只提供 authenticatedFetch，无此函数，故在此自备。
    // 注意：getAuthToken() 返回 "bearer <jwt>"（带前缀），但后端 Query(alias="token") 期望纯 JWT，
    // 故需剥掉前缀。
    appendToken(url) {
        let token = (typeof getAuthToken === 'function') ? getAuthToken() : localStorage.getItem('access_token');
        if (!token) return url;
        // 剥掉 "bearer " / "Bearer " 前缀
        const idx = token.indexOf(' ');
        if (idx > 0) token = token.slice(idx + 1);
        const sep = url.indexOf('?') === -1 ? '?' : '&';
        return `${url}${sep}token=${encodeURIComponent(token)}`;
    }

    // 按需加载 Chart.js（index.html 已加载 chart.min.js，此函数仅在缺失时兜底）
    loadChartJs() {
        return new Promise((resolve) => {
            if (window.Chart) {
                resolve(window.Chart);
                return;
            }
            const script = document.createElement('script');
            script.src = 'static/libs/chart.min.js';
            script.onload = () => resolve(window.Chart);
            script.onerror = () => resolve(null);
            document.head.appendChild(script);
        });
    }

    // 获取状态徽章样式
    getStatusBadgeClass(status) {
        switch (status) {
            case 'processing':
            case 'pending':
                return 'bg-warning';
            case 'available':
            case 'completed':
            case 'inactive':
                return 'bg-success';
            case 'error':
            case 'failed':
                return 'bg-danger';
            case 'running':
            case 'training':
            case 'active':
            case 'downloading_model':
                return 'bg-primary';
            case 'cancelled':
                return 'bg-secondary';
            default:
                return 'bg-secondary';
        }
    }

    // 获取任务类型文本
    getTaskTypeText(taskType) {
        switch (taskType) {
            case 'detection':
                return '目标检测';
            case 'segmentation':
                return '实例分割';
            case 'pose':
                return '关键点/姿态估计';
            case 'obb':
                return '旋转框检测';
            case 'detect':
                return '目标检测';
            case 'segment':
                return '实例分割';
            case 'keypoints':
                return '关键点/姿态估计';
            default:
                return taskType || '目标检测';
        }
    }

    // 检查任务类型是否匹配（支持统一的任务类型）
    isTaskTypeMatch(datasetTask, selectedTask) {
        // 统一任务类型映射
        const taskTypeMap = {
            'detection': ['detection', 'detect'],
            'segmentation': ['segmentation', 'segment'],
            'pose': ['pose', 'keypoints'],
            'obb': ['obb']
        };
        
        // 查找对应的统一任务类型组
        for (const [unifiedType, variants] of Object.entries(taskTypeMap)) {
            if (variants.includes(datasetTask) && variants.includes(selectedTask)) {
                return true;
            }
        }
        
        // 如果没有找到映射，直接比较
        return datasetTask === selectedTask;
    }

    // 加载训练任务列表
    loadTrainingTasks() {
        authenticatedFetch(`${API_URL}/training/`)
            .then(response => response.json())
            .then(tasks => {
                const tableBody = document.getElementById('training-table-body');
                
                // 检查元素是否存在，避免在不相关页面调用时出错
                if (!tableBody) {
                    console.log('训练任务表格元素不存在，跳过更新');
                    return;
                }
                
                tableBody.innerHTML = '';

                if (tasks.length === 0) {
                    tableBody.innerHTML = '<tr><td colspan="8" class="text-center">暂无训练任务</td></tr>';
                    return;
                }

                // 折叠状态保留（跨自动刷新）
                if (!this.collapsedTasks) this.collapsedTasks = new Set();

                // 构建父子映射（迭代树）
                const taskMap = new Map();
                tasks.forEach(t => taskMap.set(t.id, t));
                const childrenMap = new Map(); // parent_task_id -> [子任务]
                tasks.forEach(t => {
                    if (t.parent_task_id) {
                        if (!childrenMap.has(t.parent_task_id)) childrenMap.set(t.parent_task_id, []);
                        childrenMap.get(t.parent_task_id).push(t);
                    }
                });

                // 递归渲染任务行（深度缩进树）
                const renderTree = (task, depth) => {
                    const children = childrenMap.get(task.id) || [];
                    const row = document.createElement('tr');
                    row.classList.add('text-center');
                    if (depth > 0) row.classList.add('child-row');
                    row.dataset.parentId = task.parent_task_id || '';
                    row.dataset.taskId = task.id;
                    // 获取任务类型显示文本
                    const taskType = task.parameters && task.parameters.task_type ? task.parameters.task_type : 'detect';
                    const taskTypeText = this.getTaskTypeText(taskType);

                    const isCollapsed = this.collapsedTasks.has(task.id);
                    // 折叠按钮：有子任务才显示
                    const toggleHtml = children.length > 0
                        ? `<span class="tree-toggle" data-task-id="${task.id}" style="cursor:pointer;margin-right:6px;display:inline-block;width:16px;">${isCollapsed ? '▶' : '▼'}</span>`
                        : '<span style="display:inline-block;width:16px;margin-right:6px;"></span>';

                    row.innerHTML = `
                        <td style="padding-left:${depth * 24 + 16}px;text-align:left;white-space:nowrap;">${toggleHtml}${task.name}</td>
                        <td>${task.start_time ? new Date(task.start_time).toLocaleString() : '-'}</td>
                        <td>${task.end_time ? new Date(task.end_time).toLocaleString() : '-'}</td>
                        <td>${taskTypeText}</td>
                        <td><span class="badge ${this.getStatusBadgeClass(task.status)}">${this.getStatusText(task.status)}</span></td>
                        <td>
                            ${task.status === 'pending' ? `<button class="btn btn-sm btn-success start-training" data-id="${task.id}">开始训练</button>` : ''}
                            ${task.status === 'running' || task.status === 'training' || task.status === 'downloading_model' || task.status === 'pending' ? `<button class="btn btn-sm btn-warning stop-training" data-id="${task.id}">停止训练</button>` : ''}
                            ${(task.status === 'cancelled' || task.status === 'failed') ? `<button class="btn btn-sm btn-success resume-training" data-id="${task.id}">继续训练</button>` : ''}
                            ${task.status === 'running' || task.status === 'completed' ? `<button class="btn btn-sm btn-info tensorboard" data-id="${task.id}">TensorBoard</button>` : ''}
                            <button class="btn btn-sm btn-primary view-details" data-id="${task.id}">训练详情</button>
                            ${task.status === 'completed' ? `<button class="btn btn-sm btn-success metrics-overview" data-id="${task.id}">训练指标曲线</button>` : ''}
                            ${task.status === 'completed' ? `<button class="btn btn-sm btn-primary iterate-training" data-id="${task.id}">迭代训练</button>` : ''}
                            ${task.status === 'running' || task.status === 'training' || task.status === 'downloading_model' || task.status === 'completed' || task.status === 'failed' || task.status === 'cancelled' ? `<button class="btn btn-sm btn-secondary view-logs" data-id="${task.id}">查看日志</button>` : ''}
                            ${task.status === 'completed' ? `<button class="btn btn-sm btn-success export-models" data-id="${task.id}">导出模型</button>` : ''}
                            ${(task.iteration !== undefined && task.iteration > 1) || task.parent_task_id ? `<button class="btn btn-sm btn-info compare-lineage" data-id="${task.id}">迭代谱系</button>` : ''}
                            ${task.status !== 'running' && task.status !== 'training' && task.status !== 'downloading_model' ? `<button class="btn btn-sm btn-danger delete-training" data-id="${task.id}">删除</button>` : ''}
                        </td>
                    `;
                    tableBody.appendChild(row);

                    // 递归渲染子任务：若当前任务被折叠则隐藏整个子树
                    if (isCollapsed) {
                        setSubtreeHidden(task.id);
                    } else {
                        children.forEach(child => renderTree(child, depth + 1));
                    }
                };

                // 标记某任务的整个子树为隐藏（折叠时）
                const setSubtreeHidden = (parentId) => {
                    const childRows = tableBody.querySelectorAll(`tr[data-parent-id="${parentId}"]`);
                    childRows.forEach(r => {
                        r.style.display = 'none';
                        setSubtreeHidden(r.dataset.taskId);
                    });
                };

                // 渲染根任务（无父任务，或父任务不在列表中）
                const rootTasks = tasks.filter(t => !t.parent_task_id || !taskMap.has(t.parent_task_id));
                rootTasks.forEach(task => renderTree(task, 0));

                // 折叠/展开切换（递归隐藏/显示整个子树 + 记录状态）
                const setSubtreeVisibility = (parentId, visible) => {
                    const childRows = tableBody.querySelectorAll(`tr[data-parent-id="${parentId}"]`);
                    childRows.forEach(r => {
                        r.style.display = visible ? '' : 'none';
                        setSubtreeVisibility(r.dataset.taskId, visible);
                    });
                };
                tableBody.querySelectorAll('.tree-toggle').forEach(toggle => {
                    toggle.addEventListener('click', (e) => {
                        e.stopPropagation();
                        const taskId = toggle.dataset.taskId;
                        const isCollapsed = toggle.textContent === '▶';
                        if (isCollapsed) {
                            // 展开：移除折叠状态
                            if (this.collapsedTasks.has(taskId)) this.collapsedTasks.delete(taskId);
                        } else {
                            // 折叠：记录状态
                            this.collapsedTasks.add(taskId);
                        }
                        setSubtreeVisibility(taskId, isCollapsed);
                        toggle.textContent = isCollapsed ? '▼' : '▶';
                    });
                });

                // 绑定按钮事件
                document.querySelectorAll('.start-training').forEach(button => {
                    button.addEventListener('click', (e) => {
                        const taskId = e.target.getAttribute('data-id');
                        this.startTraining(taskId);
                    });
                });

                document.querySelectorAll('.stop-training').forEach(button => {
                    button.addEventListener('click', (e) => {
                        const taskId = e.target.getAttribute('data-id');
                        this.stopTraining(taskId);
                    });
                });

                document.querySelectorAll('.resume-training').forEach(button => {
                    button.addEventListener('click', (e) => {
                        const taskId = e.target.getAttribute('data-id');
                        this.resumeTraining(taskId);
                    });
                });

                document.querySelectorAll('.tensorboard').forEach(button => {
                    button.addEventListener('click', (e) => {
                        const taskId = e.target.getAttribute('data-id');
                        this.openTensorBoard(taskId);
                    });
                });

                // 绑定训练详情按钮事件
                document.querySelectorAll('.view-details').forEach(button => {
                    button.addEventListener('click', (e) => {
                        const taskId = e.target.getAttribute('data-id');
                        this.viewTrainingDetails(taskId);
                    });
                });

                // 绑定查看日志按钮事件
                document.querySelectorAll('.view-logs').forEach(button => {
                    button.addEventListener('click', (e) => {
                        const taskId = e.target.getAttribute('data-id');
                        this.viewTrainingLogs(taskId);
                    });
                });

                // 绑定导出模型按钮事件
                document.querySelectorAll('.export-models').forEach(button => {
                    button.addEventListener('click', (e) => {
                        const taskId = e.target.getAttribute('data-id');
                        if (typeof exportModelsManager !== 'undefined') {
                            exportModelsManager.exportModels(taskId);
                        } else {
                            console.error('ExportModelsManager is not available');
                            showAlert('导出模型功能不可用', 'danger');
                        }
                    });
                });

                // 绑定迭代谱系对比按钮事件（T12）
                document.querySelectorAll('.compare-lineage').forEach(button => {
                    button.addEventListener('click', (e) => {
                        const taskId = e.target.getAttribute('data-id');
                        this.showLineageCompare(taskId);
                    });
                });

                // 绑定训练指标曲线总页面按钮事件
                document.querySelectorAll('.metrics-overview').forEach(button => {
                    button.addEventListener('click', (e) => {
                        const taskId = e.target.getAttribute('data-id');
                        this.showMetricsOverview(taskId);
                    });
                });

                // 绑定迭代训练按钮事件（tab3 移出详情弹窗后，从列表打开迭代表单）
                document.querySelectorAll('.iterate-training').forEach(button => {
                    button.addEventListener('click', (e) => {
                        const taskId = e.target.getAttribute('data-id');
                        this.showIterateModal(taskId);
                    });
                });

                // 绑定删除按钮事件
                document.querySelectorAll('.delete-training').forEach(button => {
                    button.addEventListener('click', (e) => {
                        const taskId = e.target.getAttribute('data-id');
                        this.deleteTraining(taskId);
                    });
                });
            })
            .catch(error => {
                console.error('Error loading training tasks:', error);
                showAlert('加载训练任务失败', 'danger');
            });
    }

    // 启动训练任务列表的自动刷新
    startTrainingTasksAutoRefresh() {
        // 清除已有定时器
        if (this.trainingTasksRefreshInterval) {
            clearInterval(this.trainingTasksRefreshInterval);
        }
        
        // 每10秒自动刷新一次
        this.trainingTasksRefreshInterval = setInterval(() => this.loadTrainingTasks(), 10000);
    }

    // 停止训练任务列表的自动刷新
    stopTrainingTasksAutoRefresh() {
        if (this.trainingTasksRefreshInterval) {
            clearInterval(this.trainingTasksRefreshInterval);
            this.trainingTasksRefreshInterval = null;
        }
    }

    // 绑定训练页面事件
    bindTrainingEvents() {
        // 不再自动刷新（改为手动"任务刷新"按钮）
        
        const addButton = document.getElementById('add-training-btn');
        if (addButton) {
            addButton.addEventListener('click', () => this.showAddTrainingModal());
        }

        // 手动刷新训练任务列表按钮
        const refreshBtn = document.getElementById('refresh-training-btn');
        if (refreshBtn) {
            refreshBtn.addEventListener('click', () => this.loadTrainingTasks());
        }

        // 绑定重启TensorBoard按钮事件
        const restartTensorboardBtn = document.getElementById('restart-tensorboard-btn');
        if (restartTensorboardBtn) {
            restartTensorboardBtn.addEventListener('click', () => this.restartTensorBoard());
        }
    }

    // 显示添加训练任务模态框
    showAddTrainingModal() {
        const modalTitle = document.querySelector('.modal-title');
        const modalBody = document.querySelector('.modal-body');
        const modalSubmit = document.getElementById('modalSubmit');

        modalTitle.textContent = '创建训练任务';

        // 获取模板内容
        const template = document.getElementById('add-training-template');
        modalBody.innerHTML = template.innerHTML;

        // 加载数据集和模型选项
        this.loadDatasetOptions();
        this.loadModelOptions();

        // 显示模态框
        modal.show();

        // 绑定设备类型选择事件
        const deviceTypeSelect = document.getElementById('device-type');
        if (deviceTypeSelect) {
            const self = this; // 保存TrainingManager实例的引用
            deviceTypeSelect.addEventListener('change', function() {
                const cpuOptions = document.querySelectorAll('.cpu-option');
                const gpuOptions = document.querySelectorAll('.gpu-option');
                const ascendOptions = document.querySelectorAll('.ascend-option');

                if (this.value === 'cpu') {
                    cpuOptions.forEach(option => option.style.display = 'block');
                    gpuOptions.forEach(option => option.style.display = 'none');
                    ascendOptions.forEach(option => option.style.display = 'none');
                    
                    // 获取系统CPU核心数并显示建议值
                    self.getSystemCpuCores();
                } else if (this.value === 'gpu') {
                    cpuOptions.forEach(option => option.style.display = 'none');
                    gpuOptions.forEach(option => option.style.display = 'block');
                    ascendOptions.forEach(option => option.style.display = 'none');
                    
                    // 自动获取GPU信息（如果尚未获取）
                    const gpuInfoDiv = document.getElementById('gpu-info');
                    if (gpuInfoDiv && gpuInfoDiv.style.display === 'none') {
                        // 触发获取GPU信息按钮的点击事件
                        const getGpuInfoBtn = document.getElementById('get-gpu-info');
                        if (getGpuInfoBtn) {
                            getGpuInfoBtn.click();
                        }
                    }
                } else if (this.value === 'ascend') {
                    cpuOptions.forEach(option => option.style.display = 'none');
                    gpuOptions.forEach(option => option.style.display = 'none');
                    ascendOptions.forEach(option => option.style.display = 'block');
                }
            });
        }
        
        // 绑定任务类型选择事件，用于过滤模型和数据集选项
        const taskTypeSelect = document.getElementById('training-task-type');
        if (taskTypeSelect) {
            taskTypeSelect.addEventListener('change', function() {
                // 任务类型改变时重新加载模型和数据集选项
                this.loadModelOptions();
                this.loadDatasetOptions();
            }.bind(this));
        }
        
        // 添加获取系统CPU核心数的方法
        this.getSystemCpuCores = async function() {
            try {
                const response = await authenticatedFetch(`${API_URL}/training/device-info`);
                const data = await response.json();
                
                if (data.cpu_cores) {
                    // 显示当前的核心数
                    const cpuCurrentValue = document.getElementById('cpu-current-value');
                    if (cpuCurrentValue) {
                        cpuCurrentValue.textContent = data.cpu_cores;
                    }
                    
                    // 如果用户尚未修改过CPU核心数，设置为当前值
                    const cpuCoresInput = document.getElementById('cpu-cores');
                    if (cpuCoresInput && cpuCoresInput.value === '8') { // 默认值从4改为8
                        // 只有当值还是默认值8时才更新为当前值
                        cpuCoresInput.value = data.cpu_cores;
                    }
                }
            } catch (error) {
                console.error('获取CPU核心数信息失败:', error);
                // 即使获取失败，也显示一个默认的当前值
                const cpuCurrentValue = document.getElementById('cpu-current-value');
                if (cpuCurrentValue) {
                    cpuCurrentValue.textContent = '4';
                }
            }
        };

        // 绑定获取GPU信息按钮事件
        const getGpuInfoBtn = document.getElementById('get-gpu-info');
        const gpuInfoDiv = document.getElementById('gpu-info');
        const gpuSelect = document.getElementById('gpu-select');
        const gpuMemoryInput = document.getElementById('gpu-memory');
        const memoryInfoDiv = document.getElementById('memory-info');
        const validateMemoryBtn = document.getElementById('validate-memory');
        const validationResultDiv = document.getElementById('validation-result');

        if (getGpuInfoBtn) {
            getGpuInfoBtn.addEventListener('click', async () => {
                try {
                    // 显示加载中状态
                    getGpuInfoBtn.disabled = true;
                    getGpuInfoBtn.textContent = '获取中...';

                    const response = await authenticatedFetch(`${API_URL}/training/all-gpus-info`);
                    const data = await response.json();

                    // 恢复按钮状态
                    getGpuInfoBtn.disabled = false;
                    getGpuInfoBtn.textContent = '获取GPU信息';

                    if (data.has_gpu) {
                        // 清空GPU选择框
                        gpuSelect.innerHTML = '';

                        // 添加GPU选项
                        data.gpus.forEach(gpu => {
                            const option = document.createElement('option');
                            option.value = gpu.index;
                            option.textContent = gpu.display_name;
                            option.dataset.memory = gpu.free_memory;
                            option.dataset.recommended = gpu.recommended_memory;
                            option.dataset.totalMemory = gpu.total_memory;
                            option.dataset.usedMemory = gpu.used_memory;
                            option.dataset.name = gpu.name;
                            gpuSelect.appendChild(option);
                        });

                        // 设置默认显存值
                        const selectedGpu = data.gpus[0];
                        gpuMemoryInput.value = selectedGpu.recommended_memory;
                        memoryInfoDiv.innerHTML = `
                            <div>GPU名称: ${selectedGpu.name}</div>
                            <div>总显存: ${selectedGpu.total_memory} MB</div>
                            <div>已用显存: ${selectedGpu.used_memory} MB</div>
                            <div>可用显存: ${selectedGpu.free_memory} MB</div>
                            <div class="text-success">推荐显存: ${selectedGpu.recommended_memory} MB</div>
                        `;

                        // 显示GPU信息
                        gpuInfoDiv.style.display = 'block';
                    } else {
                        showAlert('没有可用的GPU，请使用CPU模式训练', 'warning');
                        deviceTypeSelect.value = 'cpu';
                        deviceTypeSelect.dispatchEvent(new Event('change'));
                    }
                } catch (error) {
                    console.error('获取GPU信息失败:', error);
                    showAlert('获取GPU信息失败，请检查网络连接', 'danger');

                    // 恢复按钮状态
                    getGpuInfoBtn.disabled = false;
                    getGpuInfoBtn.textContent = '获取GPU信息';
                }
            });
        }

        // 绑定获取昇腾NPU信息按钮事件
        const getAscendInfoBtn = document.getElementById('get-ascend-info');
        const ascendInfoDiv = document.getElementById('ascend-info');
        const ascendSelect = document.getElementById('ascend-select');
        const ascendMemoryInput = document.getElementById('ascend-memory');
        const ascendMemoryInfoDiv = document.getElementById('ascend-memory-info');
        const validateAscendMemoryBtn = document.getElementById('validate-ascend-memory');
        const ascendValidationResultDiv = document.getElementById('ascend-validation-result');

        if (getAscendInfoBtn) {
            getAscendInfoBtn.addEventListener('click', async () => {
                try {
                    // 显示加载中状态
                    getAscendInfoBtn.disabled = true;
                    getAscendInfoBtn.textContent = '获取中...';

                    const response = await authenticatedFetch(`${API_URL}/training/ascend-info`);
                    const data = await response.json();

                    // 恢复按钮状态
                    getAscendInfoBtn.disabled = false;
                    getAscendInfoBtn.textContent = '获取昇腾信息';

                    if (data.has_ascend) {
                        // 清空昇腾选择框
                        ascendSelect.innerHTML = '';

                        // 添加昇腾NPU选项
                        data.ascends.forEach(ascend => {
                            const option = document.createElement('option');
                            option.value = ascend.index;
                            option.textContent = ascend.display_name;
                            option.dataset.memory = ascend.free_memory;
                            option.dataset.recommended = ascend.recommended_memory;
                            option.dataset.totalMemory = ascend.total_memory;
                            option.dataset.usedMemory = ascend.used_memory;
                            option.dataset.name = ascend.name;
                            ascendSelect.appendChild(option);
                        });

                        // 设置默认内存值
                        const selectedAscend = data.ascends[0];
                        ascendMemoryInput.value = selectedAscend.recommended_memory;
                        ascendMemoryInfoDiv.innerHTML = `
                            <div>昇腾NPU型号: ${selectedAscend.name}</div>
                            <div>总内存: ${selectedAscend.total_memory} MB</div>
                            <div>已用内存: ${selectedAscend.used_memory} MB</div>
                            <div>可用内存: ${selectedAscend.free_memory} MB</div>
                            <div class="text-success">推荐内存: ${selectedAscend.recommended_memory} MB</div>
                        `;

                        // 显示昇腾信息
                        ascendInfoDiv.style.display = 'block';
                    } else {
                        showAlert('没有可用的昇腾NPU，请使用其他模式训练', 'warning');
                        deviceTypeSelect.value = 'cpu';
                        deviceTypeSelect.dispatchEvent(new Event('change'));
                    }
                } catch (error) {
                    console.error('获取昇腾NPU信息失败:', error);
                    showAlert('获取昇腾NPU信息失败，请检查网络连接', 'danger');

                    // 恢复按钮状态
                    getAscendInfoBtn.disabled = false;
                    getAscendInfoBtn.textContent = '获取昇腾信息';
                }
            });
        }

        // 绑定自动选择GPU复选框事件
        const autoSelectGpuCheckbox = document.getElementById('auto-select-gpu');
        const manualGpuSelection = document.getElementById('manual-gpu-selection');
        
        if (autoSelectGpuCheckbox) {
            autoSelectGpuCheckbox.addEventListener('change', function() {
                if (this.checked) {
                    // 如果勾选了自动选择GPU，则禁用手动GPU选择
                    if (gpuSelect) {
                        gpuSelect.disabled = true;
                        gpuSelect.selectedIndex = -1; // 清除选择
                    }
                    // 显存限制显示为自动且不可修改
                    gpuMemoryInput.value = '-1';
                    gpuMemoryInput.disabled = true;
                    memoryInfoDiv.innerHTML = '<div class="text-info">自动选择最空闲的GPU进行训练</div>';
                } else {
                    // 如果取消勾选，则启用手动GPU选择
                    if (gpuSelect) {
                        gpuSelect.disabled = false;
                    }
                    gpuMemoryInput.disabled = false;
                    // 如果有选中的GPU，更新显存信息
                    if (gpuSelect && gpuSelect.selectedIndex >= 0) {
                        const selectedOption = gpuSelect.options[gpuSelect.selectedIndex];
                        const freeMemory = parseInt(selectedOption.dataset.memory);
                        const recommendedMemory = parseInt(selectedOption.dataset.recommended);
                        const totalMemory = parseInt(selectedOption.dataset.totalMemory);
                        const usedMemory = parseInt(selectedOption.dataset.usedMemory);
                        const gpuName = selectedOption.dataset.name;

                        gpuMemoryInput.value = recommendedMemory;

                        memoryInfoDiv.innerHTML = `
                            <div>GPU名称: ${gpuName}</div>
                            <div>总显存: ${totalMemory} MB</div>
                            <div>已用显存: ${usedMemory} MB</div>
                            <div>可用显存: ${freeMemory} MB</div>
                            <div class="text-success">推荐显存: ${recommendedMemory} MB</div>
                        `;
                    }
                }
            });
        }

        // 绑定GPU选择改变事件
        if (gpuSelect) {
            gpuSelect.addEventListener('change', function() {
                // 如果启用了自动选择GPU，则不处理手动选择
                if (autoSelectGpuCheckbox && autoSelectGpuCheckbox.checked) {
                    return;
                }
                
                // 获取所有选中的选项（多选情况）
                const selectedOptions = Array.from(this.selectedOptions);
                
                if (selectedOptions.length > 0) {
                    // 计算选中GPU的总显存
                    let totalMemory = 0;
                    let usedMemory = 0;
                    let freeMemory = 0;
                    let recommendedMemory = 0;
                    let gpuNames = [];
                    
                    selectedOptions.forEach(option => {
                        totalMemory += parseInt(option.dataset.totalMemory);
                        usedMemory += parseInt(option.dataset.usedMemory);
                        freeMemory += parseInt(option.dataset.memory);
                        recommendedMemory += parseInt(option.dataset.recommended);
                        gpuNames.push(option.dataset.name);
                    });
                    
                    // 对于多GPU，使用总的推荐显存
                    if (selectedOptions.length > 1) {
                        gpuMemoryInput.value = recommendedMemory;
                        memoryInfoDiv.innerHTML = `
                            <div>选中GPU: ${selectedOptions.length} 个</div>
                            <div>GPU名称: ${gpuNames.join(', ')}</div>
                            <div>总显存: ${totalMemory} MB</div>
                            <div>已用显存: ${usedMemory} MB</div>
                            <div>可用显存: ${freeMemory} MB</div>
                            <div class="text-success">推荐显存(总和): ${recommendedMemory} MB</div>
                        `;
                    } else {
                        // 单GPU情况
                        const selectedOption = selectedOptions[0];
                        const freeMemory = parseInt(selectedOption.dataset.memory);
                        const recommendedMemory = parseInt(selectedOption.dataset.recommended);
                        const totalMemory = parseInt(selectedOption.dataset.totalMemory);
                        const usedMemory = parseInt(selectedOption.dataset.usedMemory);
                        const gpuName = selectedOption.dataset.name;

                        gpuMemoryInput.value = recommendedMemory;

                        memoryInfoDiv.innerHTML = `
                            <div>GPU名称: ${gpuName}</div>
                            <div>总显存: ${totalMemory} MB</div>
                            <div>已用显存: ${usedMemory} MB</div>
                            <div>可用显存: ${freeMemory} MB</div>
                            <div class="text-success">推荐显存: ${recommendedMemory} MB</div>
                        `;
                    }
                } else {
                    // 没有选择GPU
                    memoryInfoDiv.innerHTML = '<div class="text-warning">请选择至少一个GPU</div>';
                }
            });
        }

        // 绑定验证显存设置按钮事件
        if (validateMemoryBtn) {
            validateMemoryBtn.addEventListener('click', async () => {
                const gpuMemory = parseInt(gpuMemoryInput.value);
                const gpuIndex = parseInt(gpuSelect.value);

                if (isNaN(gpuMemory) || gpuMemory <= 0) {
                    validationResultDiv.innerHTML = '<div class="text-danger">请输入有效的显存值</div>';
                    return;
                }

                try {
                    // 显示加载中状态
                    validateMemoryBtn.disabled = true;
                    validateMemoryBtn.textContent = '验证中...';

                    const response = await authenticatedFetch(`${API_URL}/training/validate-gpu-memory`, {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/json'
                        },
                        body: JSON.stringify({
                            gpu_memory: gpuMemory,
                            gpu_index: gpuIndex
                        })
                    });

                    const data = await response.json();

                    // 恢复按钮状态
                    validateMemoryBtn.disabled = false;
                    validateMemoryBtn.textContent = '验证显存设置';

                    if (data.valid) {
                        validationResultDiv.innerHTML = `<div class="text-success">${data.message}</div>`;
                    } else {
                        validationResultDiv.innerHTML = `<div class="text-danger">${data.message}</div>`;
                    }
                } catch (error) {
                    console.error('验证显存设置失败:', error);
                    validationResultDiv.innerHTML = '<div class="text-danger">验证显存设置失败，请检查网络连接</div>';

                    // 恢复按钮状态
                    validateMemoryBtn.disabled = false;
                    validateMemoryBtn.textContent = '验证显存设置';
                }
            });
        }

        // 绑定昇腾NPU选择改变事件
        if (ascendSelect) {
            ascendSelect.addEventListener('change', function() {
                const selectedOption = this.options[this.selectedIndex];
                const freeMemory = parseInt(selectedOption.dataset.memory);
                const recommendedMemory = parseInt(selectedOption.dataset.recommended);
                const totalMemory = parseInt(selectedOption.dataset.totalMemory);
                const usedMemory = parseInt(selectedOption.dataset.usedMemory);
                const ascendName = selectedOption.dataset.name;

                ascendMemoryInput.value = recommendedMemory;

                ascendMemoryInfoDiv.innerHTML = `
                    <div>昇腾NPU型号: ${ascendName}</div>
                    <div>总内存: ${totalMemory} MB</div>
                    <div>已用内存: ${usedMemory} MB</div>
                    <div>可用内存: ${freeMemory} MB</div>
                    <div class="text-success">推荐内存: ${recommendedMemory} MB</div>
                `;
            });
        }

        // 绑定验证昇腾内存设置按钮事件
        if (validateAscendMemoryBtn) {
            validateAscendMemoryBtn.addEventListener('click', async () => {
                const ascendMemory = parseInt(ascendMemoryInput.value);
                const ascendIndex = parseInt(ascendSelect.value);

                if (isNaN(ascendMemory) || ascendMemory <= 0) {
                    ascendValidationResultDiv.innerHTML = '<div class="text-danger">请输入有效的内存值</div>';
                    return;
                }

                try {
                    // 显示加载中状态
                    validateAscendMemoryBtn.disabled = true;
                    validateAscendMemoryBtn.textContent = '验证中...';

                    const response = await authenticatedFetch(`${API_URL}/training/validate-ascend-memory`, {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/json'
                        },
                        body: JSON.stringify({
                            ascend_memory: ascendMemory,
                            ascend_index: ascendIndex
                        })
                    });

                    const data = await response.json();

                    // 恢复按钮状态
                    validateAscendMemoryBtn.disabled = false;
                    validateAscendMemoryBtn.textContent = '验证内存设置';

                    if (data.valid) {
                        ascendValidationResultDiv.innerHTML = `<div class="text-success">${data.message}</div>`;
                    } else {
                        ascendValidationResultDiv.innerHTML = `<div class="text-danger">${data.message}</div>`;
                    }
                } catch (error) {
                    console.error('验证昇腾内存设置失败:', error);
                    ascendValidationResultDiv.innerHTML = '<div class="text-danger">验证昇腾内存设置失败，请检查网络连接</div>';

                    // 恢复按钮状态
                    validateAscendMemoryBtn.disabled = false;
                    validateAscendMemoryBtn.textContent = '验证内存设置';
                }
            });
        }

        // 绑定矩形训练模式切换事件
        const enableRectTraining = document.getElementById('enable-rect-training');
        if (enableRectTraining) {
            enableRectTraining.addEventListener('change', function() {
                const squareSizeContainer = document.getElementById('square-size-container');
                const rectSizeContainer = document.getElementById('rect-size-container');

                if (this.checked) {
                    // 启用矩形训练模式
                    squareSizeContainer.style.display = 'none';
                    rectSizeContainer.style.display = 'block';
                } else {
                    // 禁用矩形训练模式
                    squareSizeContainer.style.display = 'block';
                    rectSizeContainer.style.display = 'none';
                }
            });
        }

        // 绑定提交按钮事件
        modalSubmit.onclick = () => this.submitAddTraining();
    }

    // 加载数据集选项
    loadDatasetOptions() {
        authenticatedFetch(`${API_URL}/datasets/`)
            .then(response => response.json())
            .then(datasets => {
                const select = document.getElementById('training-dataset');

                // 检查是否存在任务类型选择器
                const taskTypeSelect = document.getElementById('training-task-type');
                let selectedTaskType = null;
                if (taskTypeSelect) {
                    selectedTaskType = taskTypeSelect.value;
                }
                
                // 清理之前可能添加的提示选项（值为空且被禁用的选项）
                const previousPlaceholderOptions = Array.from(select.children).filter(option => 
                    option.value === '' && option.disabled === true && option.textContent.includes('没有适用于')
                );
                previousPlaceholderOptions.forEach(option => option.remove());
                
                // 清空现有选项（保留第一个默认选项和optgroup）
                // 先查找现有的optgroup
                const existingInternalGroup = Array.from(select.children).find(child => 
                    child.tagName === 'OPTGROUP' && child.label === '内部数据集'
                );
                const existingExternalGroup = Array.from(select.children).find(child => 
                    child.tagName === 'OPTGROUP' && child.label === '外部数据集'
                );
                
                // 清空现有optgroup的内容，而不是删除optgroup本身
                if (existingInternalGroup) {
                    existingInternalGroup.innerHTML = '';
                }
                if (existingExternalGroup) {
                    existingExternalGroup.innerHTML = '';
                }
                
                // 使用现有的optgroup或创建新的
                const internalGroup = existingInternalGroup || document.createElement('optgroup');
                if (!existingInternalGroup) {
                    internalGroup.label = '内部数据集';
                }
                
                const externalGroup = existingExternalGroup || document.createElement('optgroup');
                if (!existingExternalGroup) {
                    externalGroup.label = '外部数据集';
                }

                // 计数器
                let internalCount = 0;
                let externalCount = 0;

                datasets.forEach(dataset => {
                    if (dataset.status === 'available') {
                        // 如果选择了任务类型，则只显示匹配任务类型的数据集
                        if (selectedTaskType && dataset.task && !this.isTaskTypeMatch(dataset.task, selectedTaskType)) {
                            return; // 跳过不匹配的数据集
                        }
                        
                        const option = document.createElement('option');
                        option.value = dataset.id;

                        // 判断是否为外部数据集
                        if (dataset.is_external) {
                            option.textContent = `${dataset.name} - ${dataset.task || '未指定任务类型'}`;
                            externalGroup.appendChild(option);
                            externalCount++;
                        } else {
                            option.textContent = `${dataset.name} - ${dataset.task || '未指定任务类型'}`;
                            internalGroup.appendChild(option);
                            internalCount++;
                        }
                    }
                });

                // 添加组到选择框（只有当optgroup不存在时才添加）
                if (internalCount > 0 && !existingInternalGroup) {
                    select.appendChild(internalGroup);
                }

                if (externalCount > 0 && !existingExternalGroup) {
                    select.appendChild(externalGroup);
                }

                // 如果没有数据集，添加提示
                if (internalCount === 0 && externalCount === 0) {
                    const option = document.createElement('option');
                    option.value = '';
                    option.textContent = `没有适用于 ${selectedTaskType || '当前任务类型'} 的数据集`;
                    option.disabled = true;
                    select.appendChild(option);
                }
            })
            .catch(error => {
                console.error('Error loading dataset options:', error);
            });
    }

    // 加载模型选项
    loadModelOptions() {
        authenticatedFetch(`${API_URL}/models/`)
            .then(response => response.json())
            .then(models => {
                const select = document.getElementById('training-model');
                
                // 检查是否存在任务类型选择器
                const taskTypeSelect = document.getElementById('training-task-type');
                let selectedTaskType = null;
                if (taskTypeSelect) {
                    selectedTaskType = taskTypeSelect.value;
                }
                
                // 清理之前可能添加的提示选项（值为空且被禁用的选项）
                const previousPlaceholderOptions = Array.from(select.children).filter(option => 
                    option.value === '' && option.disabled === true && option.textContent.includes('没有适用于')
                );
                previousPlaceholderOptions.forEach(option => option.remove());
                
                // 清空现有选项（保留第一个默认选项和optgroup）
                // 先查找现有的optgroup
                const existingInternalGroup = Array.from(select.children).find(child => 
                    child.tagName === 'OPTGROUP' && child.label === '内部模型'
                );
                const existingExternalGroup = Array.from(select.children).find(child => 
                    child.tagName === 'OPTGROUP' && child.label === '外部模型'
                );
                
                // 清空现有optgroup的内容，而不是删除optgroup本身
                if (existingInternalGroup) {
                    existingInternalGroup.innerHTML = '';
                }
                if (existingExternalGroup) {
                    existingExternalGroup.innerHTML = '';
                }
                
                // 使用现有的optgroup或创建新的
                const internalGroup = existingInternalGroup || document.createElement('optgroup');
                if (!existingInternalGroup) {
                    internalGroup.label = '内部模型';
                }
                
                const externalGroup = existingExternalGroup || document.createElement('optgroup');
                if (!existingExternalGroup) {
                    externalGroup.label = '外部模型';
                }

                // 计数器
                let internalCount = 0;
                let externalCount = 0;
                
                models.forEach(model => {
                    // 如果选择了任务类型，则只显示匹配任务类型的模型
                    if (selectedTaskType && model.task && !this.isTaskTypeMatch(model.task, selectedTaskType)) {
                        return; // 跳过不匹配的模型
                    }
                    
                    const option = document.createElement('option');
                    option.value = model.id;
                    option.textContent = `${model.name} (${model.type}) - ${model.task || '未指定任务类型'}`;
                    
                    // 根据模型来源分组
                    if (model.source === 'external') {
                        externalGroup.appendChild(option);
                        externalCount++;
                    } else {
                        internalGroup.appendChild(option);
                        internalCount++;
                    }
                });
                
                // 添加组到选择框（只有当optgroup不存在时才添加）
                if (internalCount > 0 && !existingInternalGroup) {
                    select.appendChild(internalGroup);
                }
                
                if (externalCount > 0 && !existingExternalGroup) {
                    select.appendChild(externalGroup);
                }
                
                // 如果没有匹配的模型，添加提示
                if (internalCount === 0 && externalCount === 0) {
                    const option = document.createElement('option');
                    option.value = '';
                    option.textContent = `没有适用于 ${selectedTaskType || '当前任务类型'} 的模型`;
                    option.disabled = true;
                    select.appendChild(option);
                }
            })
            .catch(error => {
                console.error('Error loading model options:', error);
            });
    }

    // 提交添加训练任务表单
    submitAddTraining() {
        const nameInput = document.getElementById('training-name');
        const epochsInput = document.getElementById('training-epochs');
        const batchSizeInput = document.getElementById('training-batch-size');
        const imgSizeInput = document.getElementById('training-img-size');
        const lrInput = document.getElementById('training-lr');

        const datasetSelect = document.getElementById('training-dataset');

        // 检查必填字段
        if (!nameInput.value || !epochsInput.value || !batchSizeInput.value || !imgSizeInput.value || !lrInput.value) {
            showAlert('请填写必填字段', 'warning');
            return;
        }

        // 检查数据集选择
        if (!datasetSelect.value) {
            showAlert('请选择数据集', 'warning');
            return;
        }
        const datasetId = datasetSelect.value;

        const modelSelect = document.getElementById('training-model');
        const taskTypeSelect = document.getElementById('training-task-type');

        // 获取硬件配置参数
        const deviceTypeSelect = document.getElementById('device-type');
        const cpuCoresInput = document.getElementById('cpu-cores');
        const gpuMemoryInput = document.getElementById('gpu-memory');
        const ascendMemoryInput = document.getElementById('ascend-memory');
        const memoryInput = document.getElementById('memory');

        // 创建训练参数对象
        const parameters = {
            epochs: parseInt(epochsInput.value),
            batch_size: parseInt(batchSizeInput.value),
            lr0: parseFloat(lrInput.value)
        };

        // 获取矩形训练模式设置
        const enableRectTraining = document.getElementById('enable-rect-training').checked;

        // 根据矩形训练模式设置图像大小
        if (enableRectTraining) {
            // 矩形训练模式，使用宽高数组
            const imgWidth = parseInt(document.getElementById('training-img-width').value);
            const imgHeight = parseInt(document.getElementById('training-img-height').value);
            parameters.img_size = [imgWidth, imgHeight];
            parameters.rect = true; // 启用矩形训练
        } else {
            // 正方形模式，使用单一尺寸
            parameters.img_size = parseInt(imgSizeInput.value);
        }

        // 创建硬件配置对象
        const hardwareConfig = {
            device_type: deviceTypeSelect.value
        };

        // 根据设备类型添加相应的参数
        if (deviceTypeSelect.value === 'cpu') {
            // CPU核心数添加到硬件配置中，而不是参数中
            hardwareConfig.cpu_cores = parseInt(cpuCoresInput.value);
        } else if (deviceTypeSelect.value === 'gpu') {
            // 处理GPU配置
            const autoSelectGpuCheckbox = document.getElementById('auto-select-gpu');
            const gpuSelect = document.getElementById('gpu-select');
            
            // 如果启用了自动选择GPU
            if (autoSelectGpuCheckbox && autoSelectGpuCheckbox.checked) {
                // 设置自动选择GPU标志
                hardwareConfig.auto_select_gpu = true;
                // 显存设置为-1表示自动
                hardwareConfig.gpu_memory = -1;
            } else {
                // 手动选择GPU模式
                hardwareConfig.auto_select_gpu = false;
                
                // 获取GPU显存
                if (gpuMemoryInput.value === '自动') {
                    hardwareConfig.gpu_memory = -1; // 自动
                } else {
                    hardwareConfig.gpu_memory = parseInt(gpuMemoryInput.value);
                }

                // 如果用户选择了GPU，添加GPU索引
                if (gpuSelect && gpuSelect.selectedOptions.length > 0) {
                    // 获取所有选中的GPU索引
                    const selectedIndices = Array.from(gpuSelect.selectedOptions).map(option => parseInt(option.value));
                    
                    if (selectedIndices.length === 1) {
                        // 单GPU
                        hardwareConfig.gpu_index = selectedIndices[0];
                    } else {
                        // 多GPU
                        hardwareConfig.gpu_indices = selectedIndices;
                    }
                }
            }
        } else if (deviceTypeSelect.value === 'ascend') {
            // 获取昇腾NPU内存和NPU ID
            hardwareConfig.ascend_memory = parseInt(ascendMemoryInput.value);

            // 如果用户选择了特定昇腾NPU，添加NPU ID
            const ascendSelect = document.getElementById('ascend-select');
            if (ascendSelect && ascendSelect.value) {
                hardwareConfig.ascend_index = parseInt(ascendSelect.value);
            }
        }

        // 添加内存参数（临时删除内存限制20260104）
        //hardwareConfig.memory = parseInt(memoryInput.value);


        // 创建请求数据
        const data = {
            name: nameInput.value,
            model_id: modelSelect.value || null,
            task_type: taskTypeSelect.value,  // 任务类型参数
            parameters: parameters,
            hardware_config: hardwareConfig
        };

        // 添加数据集ID
        data.dataset_id = datasetId;

        // 发送请求
        authenticatedFetch(`${API_URL}/training/`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(data)
        })
        .then(response => {
            if (response.ok) {
                return response.json();
            } else {
                return response.json().then(data => {
                    throw new Error(data.detail || '创建训练任务失败');
                });
            }
        })
        .then(result => {
            // 重置按钮状态
            const modalSubmit = document.getElementById('modalSubmit');
            if (modalSubmit) {
                modalSubmit.disabled = false;
                modalSubmit.textContent = '确定';
            }
            
            modal.hide();
            this.loadTrainingTasks();
        })
        .catch(error => {
            // 重置按钮状态
            const modalSubmit = document.getElementById('modalSubmit');
            if (modalSubmit) {
                modalSubmit.disabled = false;
                modalSubmit.textContent = '确定';
            }
            
            console.error('Error creating training task:', error);
            showAlert('创建训练任务失败: ' + error.message, 'danger');
        });
    }

    // 开始训练
    startTraining(taskId) {
        // 检查任务状态
        authenticatedFetch(`${API_URL}/training/${taskId}`)
            .then(response => response.json())
            .then(task => {
                // 如果任务已经在运行中，显示提示并返回
                if (task.status === 'running' || task.status === 'training' || task.status === 'downloading_model') {
                    showAlert('该训练任务已经在运行中，请等待完成。', 'warning');
                    return;
                }

                // 显示加载中提示
                const loadingToast = document.createElement('div');
                loadingToast.className = 'toast show';
                loadingToast.style.position = 'fixed';
                loadingToast.style.top = '20px';
                loadingToast.style.right = '20px';
                loadingToast.style.backgroundColor = '#007bff';
                loadingToast.style.color = 'white';
                loadingToast.style.padding = '10px 20px';
                loadingToast.style.borderRadius = '4px';
                loadingToast.style.zIndex = '9999';
                loadingToast.innerHTML = '正在启动训练任务，请稍候...';
                document.body.appendChild(loadingToast);

                // 发送请求开始训练
                authenticatedFetch(`${API_URL}/training/${taskId}/start`, {
                    method: 'POST'
                })
                .then(async (response) => {
                    // 移除加载中提示
                    document.body.removeChild(loadingToast);

                    if (response.ok) {
                        // 显示成功提示
                        const successToast = document.createElement('div');
                        successToast.className = 'toast show';
                        successToast.style.position = 'fixed';
                        successToast.style.top = '20px';
                        successToast.style.right = '20px';
                        successToast.style.backgroundColor = '#28a745';
                        successToast.style.color = 'white';
                        successToast.style.padding = '10px 20px';
                        successToast.style.borderRadius = '4px';
                        successToast.style.zIndex = '9999';
                        successToast.innerHTML = '训练任务已启动，请等待完成。';
                        document.body.appendChild(successToast);

                        // 3秒后自动移除提示
                        setTimeout(() => {
                            document.body.removeChild(successToast);
                        }, 3000);

                        // 重新加载训练任务列表
                        this.loadTrainingTasks();

                        // 打开训练日志页面
                        this.viewTrainingLogs(taskId);
                    } else {
                        // 解析后端错误：并发检查返回 400 + {"detail": "..."}
                        let errMsg = `开始训练失败 (HTTP ${response.status})`;
                        try {
                            const errJson = await response.clone().json();
                            if (errJson && errJson.detail) {
                                errMsg = errJson.detail;
                            }
                        } catch (_) { }
                        throw new Error(errMsg);
                    }
                })
                .catch(error => {
                    // 移除加载中提示
                    if (document.body.contains(loadingToast)) {
                        document.body.removeChild(loadingToast);
                    }
                    console.error('Error starting training:', error);
                    showAlert(error.message || '开始训练失败', 'danger');
                });
            })
            .catch(error => {
                console.error('Error checking task status:', error);
                showAlert('检查任务状态失败', 'danger');
            });
    }

    // 停止训练
    async stopTraining(taskId) {
        if (!await showConfirm('确定要停止这个训练任务吗？这将终止当前的训练过程。')) {
            return;
        }

        authenticatedFetch(`${API_URL}/training/${taskId}/stop`, {
            method: 'POST'
        })
            .then(response => {
                if (response.ok) {
                    showAlert('训练已停止', 'success');
                    this.loadTrainingTasks();
                } else {
                    throw new Error('停止训练失败');
                }
            })
            .catch(error => {
                console.error('Error stopping training:', error);
                showAlert('停止训练失败', 'danger');
            });
    }

    // 继续训练
    resumeTraining(taskId) {
        // 检查任务状态
        authenticatedFetch(`${API_URL}/training/${taskId}`)
            .then(response => response.json())
            .then(task => {
                // 如果任务已经在运行中，显示提示并返回
                if (task.status === 'running' || task.status === 'training' || task.status === 'downloading_model') {
                    showAlert('该训练任务已经在运行中，请等待完成。', 'warning');
                    return;
                }

                // 显示加载中提示
                const loadingToast = document.createElement('div');
                loadingToast.className = 'toast show';
                loadingToast.style.position = 'fixed';
                loadingToast.style.top = '20px';
                loadingToast.style.right = '20px';
                loadingToast.style.backgroundColor = '#007bff';
                loadingToast.style.color = 'white';
                loadingToast.style.padding = '10px 20px';
                loadingToast.style.borderRadius = '4px';
                loadingToast.style.zIndex = '9999';
                loadingToast.innerHTML = '正在继续训练任务，请稍候...';
                document.body.appendChild(loadingToast);

                // 发送请求继续训练
                authenticatedFetch(`${API_URL}/training/${taskId}/resume`, {
                    method: 'POST'
                })
                .then(response => {
                    // 移除加载中提示
                    document.body.removeChild(loadingToast);

                    if (response.ok) {
                        // 显示成功提示
                        const successToast = document.createElement('div');
                        successToast.className = 'toast show';
                        successToast.style.position = 'fixed';
                        successToast.style.top = '20px';
                        successToast.style.right = '20px';
                        successToast.style.backgroundColor = '#28a745';
                        successToast.style.color = 'white';
                        successToast.style.padding = '10px 20px';
                        successToast.style.borderRadius = '4px';
                        successToast.style.zIndex = '9999';
                        successToast.innerHTML = '训练任务已继续，请等待完成。';
                        document.body.appendChild(successToast);

                        // 3秒后自动移除提示
                        setTimeout(() => {
                            document.body.removeChild(successToast);
                        }, 3000);

                        // 重新加载训练任务列表
                        this.loadTrainingTasks();

                        // 打开训练日志页面
                        this.viewTrainingLogs(taskId);
                    } else {
                        return response.json().then(data => {
                            throw new Error(data.detail || '继续训练失败');
                        });
                    }
                })
                .catch(error => {
                    // 移除加载中提示
                    if (document.body.contains(loadingToast)) {
                        document.body.removeChild(loadingToast);
                    }
                    console.error('Error resuming training:', error);
                    showAlert('继续训练失败: ' + error.message, 'danger');
                });
            })
            .catch(error => {
                console.error('Error checking task status:', error);
                showAlert('检查任务状态失败', 'danger');
            });
    }

    // 打开TensorBoard
    openTensorBoard(taskId) {
        // 显示加载中提示
        const loadingToast = document.createElement('div');
        loadingToast.className = 'toast show';
        loadingToast.style.position = 'fixed';
        loadingToast.style.top = '20px';
        loadingToast.style.right = '20px';
        loadingToast.style.backgroundColor = '#007bff';
        loadingToast.style.color = 'white';
        loadingToast.style.padding = '10px 20px';
        loadingToast.style.borderRadius = '4px';
        loadingToast.style.zIndex = '9999';
        loadingToast.innerHTML = '正在获取TensorBoard URL...';
        document.body.appendChild(loadingToast);

        authenticatedFetch(`${API_URL}/training/${taskId}/tensorboard`)
            .then(response => {
                if (!response.ok) {
                    throw new Error('获取TensorBoard URL失败');
                }
                return response.json();
            })
            .then(data => {
                // 移除加载中提示
                document.body.removeChild(loadingToast);

                if (data.url) {
                    // 打开TensorBoard
                    const tbWindow = window.open(data.url, '_blank');

                    // 检查窗口是否被阻止
                    if (!tbWindow || tbWindow.closed || typeof tbWindow.closed === 'undefined') {
                        // 窗口被阻止，显示提示
                        this.showModal('TensorBoard打开失败',
                            `<p>浏览器阻止了打开TensorBoard窗口。请允许弹出窗口，或者手动访问以下链接：</p>
                            <p><a href="${data.url}" target="_blank">${data.url}</a></p>
                            <p>如果TensorBoard无法显示数据，请尝试以下操作：</p>
                            <div class="d-flex justify-content-center mt-3">
                                <button id="restart-tensorboard-btn" class="btn btn-warning me-2">重启TensorBoard服务</button>
                                <button id="open-logs-folder-btn" class="btn btn-info">打开日志目录</button>
                            </div>`,
                            () => {
                                // 绑定重启按钮事件
                                document.getElementById('restart-tensorboard-btn').addEventListener('click', () => {
                                    this.restartTensorBoard();
                                });

                                // 绑定打开日志目录按钮事件
                                document.getElementById('open-logs-folder-btn').addEventListener('click', () => {
                                    this.openTensorBoardLogsFolder(taskId);
                                });
                            }
                        );
                    }
                } else {
                    throw new Error('TensorBoard URL不可用');
                }
            })
            .catch(error => {
                // 移除加载中提示
                if (document.body.contains(loadingToast)) {
                    document.body.removeChild(loadingToast);
                }
                console.error('Error opening TensorBoard:', error);

                // 显示错误提示，并提供重启选项
                this.showModal('TensorBoard打开失败',
                    `<p>打开TensorBoard时发生错误: ${error.message}</p>
                    <p>请尝试重启TensorBoard服务：</p>
                    <button id="restart-tensorboard-btn" class="btn btn-warning">重启TensorBoard服务</button>`,
                    () => {
                        // 绑定重启按钮事件
                        document.getElementById('restart-tensorboard-btn').addEventListener('click', () => {
                            this.restartTensorBoard();
                        });
                    }
                );
            });
    }

    // 重启TensorBoard服务
    restartTensorBoard() {
        console.log('Restarting TensorBoard service');

        // 显示加载提示
        const loadingToast = this.showToast('正在重启TensorBoard服务...', 'info', 10000);

        // 调用重启API
        authenticatedFetch(`${API_URL}/training/restart-tensorboard`, {
            method: 'POST'
        })
        .then(response => {
            if (!response.ok) {
                throw new Error('Failed to restart TensorBoard');
            }
            return response.json();
        })
        .then(data => {
            // 隐藏加载提示
            this.hideToast(loadingToast);

            if (data.success) {
                this.showToast('TensorBoard服务已重启，请重新打开TensorBoard', 'success', 5000);
            } else {
                this.showToast('TensorBoard服务重启失败: ' + data.message, 'error', 5000);
            }
        })
        .catch(error => {
            // 隐藏加载提示
            this.hideToast(loadingToast);

            console.error('Error restarting TensorBoard:', error);
            this.showToast('重启TensorBoard服务失败: ' + error.message, 'error', 5000);
        });
    }

    // 打开TensorBoard日志目录
    openTensorBoardLogsFolder(taskId) {
        console.log('Opening TensorBoard logs folder for task:', taskId);

        // 显示加载提示
        const loadingToast = this.showToast('正在打开日志目录...', 'info', 10000);

        // 调用API获取日志目录路径
        authenticatedFetch(`${API_URL}/training/${taskId}/logs-folder`)
        .then(response => {
            if (!response.ok) {
                throw new Error('获取日志目录路径失败');
            }
            return response.json();
        })
        .then(data => {
            // 隐藏加载提示
            this.hideToast(loadingToast);

            if (data.path) {
                // 显示成功提示
                this.showToast('已打开日志目录', 'success', 3000);
            } else {
                throw new Error('日志目录路径不可用');
            }
        })
        .catch(error => {
            // 隐藏加载提示
            this.hideToast(loadingToast);

            console.error('Error opening logs folder:', error);
            this.showToast('打开日志目录失败: ' + error.message, 'error', 5000);
        });
    }

    // 删除训练任务
    deleteTraining(taskId) {
        // 创建确认对话框
        const modal = this.createModal();

        // 创建模态框内容
        const modalContent = document.createElement('div');
        modalContent.className = 'modal-content';
        modalContent.style.backgroundColor = '#fefefe';
        modalContent.style.color = '#1f2937';
        modalContent.style.margin = '15% auto';
        modalContent.style.padding = '20px';
        modalContent.style.border = '1px solid #888';
        modalContent.style.width = '50%';
        modalContent.style.textAlign = 'center';

        // 添加标题
        const title = document.createElement('h3');
        title.textContent = '确认删除';
        modalContent.appendChild(title);

        // 添加确认信息
        const confirmText = document.createElement('p');
        confirmText.textContent = '您确定要删除这个训练任务吗？这将删除所有相关文件和数据库记录。';
        confirmText.style.marginBottom = '20px';
        modalContent.appendChild(confirmText);

        // 添加按钮容器
        const buttonContainer = document.createElement('div');
        buttonContainer.style.display = 'flex';
        buttonContainer.style.justifyContent = 'center';
        buttonContainer.style.gap = '10px';

        // 添加取消按钮
        const cancelButton = document.createElement('button');
        cancelButton.textContent = '取消';
        cancelButton.className = 'btn btn-secondary';
        cancelButton.onclick = function() {
            document.body.removeChild(modal);
        };
        buttonContainer.appendChild(cancelButton);

        // 添加确认按钮
        const confirmButton = document.createElement('button');
        confirmButton.textContent = '确认删除';
        confirmButton.className = 'btn btn-danger';
        confirmButton.onclick = () => {
            // 显示加载中状态
            confirmButton.disabled = true;
            confirmButton.textContent = '删除中...';

            // 发送删除请求
                authenticatedFetch(`${API_URL}/training/${taskId}`, {
                    method: 'DELETE'
                })
            .then(response => {
                if (response.ok) {
                    return response.json();
                } else {
                    throw new Error('删除失败');
                }
            })
            .then(data => {
                // 关闭模态框
                document.body.removeChild(modal);

                // 显示成功消息
                showAlert(`删除成功: ${data.message}`, 'success');

                // 重新加载训练任务列表
                this.loadTrainingTasks();
            })
            .catch(error => {
                console.error('Error deleting training task:', error);
                // 检查是否是404错误（任务已被删除）
                if (error.message.includes('404')) {
                    // 任务可能已被删除，但仍显示成功消息
                    showAlert('训练任务已成功删除', 'success');
                    
                    // 关闭模态框
                    document.body.removeChild(modal);
                    
                    // 重新加载训练任务列表
                    this.loadTrainingTasks();
                } else {
                    showAlert('删除训练任务失败', 'danger');
                }
                confirmButton.disabled = false;
                confirmButton.textContent = '确认删除';
            });
        };
        buttonContainer.appendChild(confirmButton);

        modalContent.appendChild(buttonContainer);
        modal.appendChild(modalContent);
        document.body.appendChild(modal);

        // 点击模态框外部关闭
        window.onclick = function(event) {
            if (event.target === modal) {
                document.body.removeChild(modal);
            }
        };
    }

    // 查看训练日志
    viewTrainingLogs(taskId) {
        // 创建一个模态框来显示日志
        const modal = this.createModal();

        // 创建模态框内容
        const modalContent = document.createElement('div');
        modalContent.className = 'modal-content';
        modalContent.style.backgroundColor = '#fefefe';
        modalContent.style.color = '#1f2937';
        modalContent.style.margin = '5% auto';
        modalContent.style.padding = '20px';
        modalContent.style.border = '1px solid #888';
        modalContent.style.width = '80%';
        modalContent.style.maxHeight = '80%';
        modalContent.style.overflow = 'auto';
        modalContent.style.position = 'relative';

        // 添加标题
        const title = document.createElement('h2');
        title.textContent = '训练日志';
        modalContent.appendChild(title);

        // 添加关闭按钮
        const closeBtn = document.createElement('span');
        closeBtn.textContent = '\u00D7';
        closeBtn.style.color = '#aaa';
        closeBtn.style.position = 'absolute';
        closeBtn.style.top = '10px';
        closeBtn.style.right = '15px';
        closeBtn.style.fontSize = '28px';
        closeBtn.style.fontWeight = 'bold';
        closeBtn.style.cursor = 'pointer';
        closeBtn.style.lineHeight = '1';
        // 清理函数：关闭弹窗并停止定时器（所有关闭路径统一调用，避免定时器泄漏）
        const cleanup = () => {
            window.memoryManager.clearInterval(autoRefresh);
            if (typeof PollingManager !== 'undefined') {
                PollingManager.removePoll(`training_logs_${taskId}`);
            }
            if (document.body.contains(modal)) {
                document.body.removeChild(modal);
            }
        };
        closeBtn.onclick = cleanup;
        modalContent.appendChild(closeBtn);

        // 添加日志内容区域
        const logContent = document.createElement('pre');
        logContent.style.backgroundColor = '#f8f9fa';
        logContent.style.color = '#1f2937';
        logContent.style.padding = '10px';
        logContent.style.borderRadius = '4px';
        logContent.style.maxHeight = '500px';
        logContent.style.overflow = 'auto';
        logContent.style.whiteSpace = 'pre-wrap';
        logContent.style.overflowWrap = 'break-word';
        logContent.textContent = '正在加载日志...';
        modalContent.appendChild(logContent);

        // 添加按钮容器
        const buttonContainer = document.createElement('div');
        buttonContainer.style.display = 'flex';
        buttonContainer.style.justifyContent = 'space-between';
        buttonContainer.style.marginTop = '15px';
        modalContent.appendChild(buttonContainer);

        // 添加左侧按钮组
        const leftButtons = document.createElement('div');
        buttonContainer.appendChild(leftButtons);

        // 添加刷新按钮
        const refreshBtn = document.createElement('button');
        refreshBtn.textContent = '刷新日志';
        refreshBtn.className = 'btn btn-primary';
        refreshBtn.style.marginRight = '10px';
        refreshBtn.onclick = () => {
            fetchLogs();
        };
        leftButtons.appendChild(refreshBtn);

        // 添加下载日志按钮
        const downloadLogBtn = document.createElement('button');
        downloadLogBtn.textContent = '下载日志';
        downloadLogBtn.className = 'btn btn-success';
        downloadLogBtn.style.marginRight = '10px';
        downloadLogBtn.onclick = () => {
            // 创建下载链接
            const downloadUrl = `${API_URL}/training/${taskId}/logs/download`;
            // 创建一个隐藏的a标签用于下载
            const a = document.createElement('a');
            a.href = downloadUrl;
            a.download = `training_logs_${taskId}.txt`;
            a.style.display = 'none';
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
        };
        leftButtons.appendChild(downloadLogBtn);

        // 添加TensorBoard按钮
        const tensorboardBtn = document.createElement('button');
        tensorboardBtn.textContent = '打开TensorBoard';
        tensorboardBtn.className = 'btn btn-info';
        tensorboardBtn.style.marginRight = '10px';
        // 保存TrainingManager实例的引用
        const self = this;
        tensorboardBtn.onclick = function() {
            // 使用保存的实例引用调用openTensorBoard函数
            self.openTensorBoard(taskId);
        };
        leftButtons.appendChild(tensorboardBtn);

        // 添加停止训练按钮（只在训练中显示）
        const stopBtn = document.createElement('button');
        stopBtn.textContent = '停止训练';
        stopBtn.className = 'btn btn-danger';
        stopBtn.style.marginRight = '10px';
        stopBtn.style.display = 'none'; // 默认隐藏，根据状态显示
        stopBtn.onclick = async () => {
            if (await showConfirm('确定要停止训练吗？这将终止当前的训练过程。')) {
                authenticatedFetch(`${API_URL}/training/${taskId}/stop`, {
                    method: 'POST'
                })
                .then(response => {
                    if (response.ok) {
                        showAlert('训练已停止', 'success');
                        // 重新加载训练任务列表
                        this.loadTrainingTasks();
                        // 刷新日志
                        fetchLogs();
                        // 隐藏停止按钮
                        stopBtn.style.display = 'none';
                    } else {
                        throw new Error('停止训练失败');
                    }
                })
                .catch(error => {
                    console.error('Error stopping training:', error);
                    showAlert('停止训练失败: ' + error.message, 'danger');
                });
            }
        };
        leftButtons.appendChild(stopBtn);

        // 添加右侧按钮组
        const rightButtons = document.createElement('div');
        buttonContainer.appendChild(rightButtons);

        // 添加关闭按钮
        const closeButton = document.createElement('button');
        closeButton.textContent = '关闭';
        closeButton.className = 'btn btn-secondary';
        closeButton.onclick = cleanup;
        rightButtons.appendChild(closeButton);

        // 将模态框添加到文档中
        modal.appendChild(modalContent);
        document.body.appendChild(modal);

        // 获取日志内容和任务状态
        const fetchLogs = () => {
            // 获取任务状态
            authenticatedFetch(`${API_URL}/training/${taskId}`)
                .then(response => {
                    if (!response.ok) {
                        // 如果是404错误，表示任务不存在
                        if (response.status === 404) {
                            // 停止轮询
                            clearInterval(autoRefresh);
                            if (typeof PollingManager !== 'undefined') {
                                PollingManager.removePoll(`training_logs_${taskId}`);
                            }

                            // 显示错误信息
                            logContent.innerHTML = '<div class="alert alert-warning">该训练任务不存在或已被删除</div>';

                            // 隐藏所有按钮
                            refreshBtn.style.display = 'none';
                            tensorboardBtn.style.display = 'none';
                            stopBtn.style.display = 'none';

                            throw new Error('训练任务不存在或已被删除');
                        }
                        throw new Error('获取任务状态失败');
                    }
                    return response.json();
                })
                .then(taskData => {
                    // 根据任务状态显示/隐藏停止按钮
                    if (taskData.status === 'training' || taskData.status === 'running' ||
                        taskData.status === 'pending' || taskData.status === 'downloading_model') {
                        stopBtn.style.display = 'inline-block';
                    } else {
                        stopBtn.style.display = 'none';
                        
                        // 如果任务已完成，停止轮询
                        if (taskData.status === 'completed') {
                            clearInterval(autoRefresh);
                            if (typeof PollingManager !== 'undefined') {
                                PollingManager.removePoll(`training_logs_${taskId}`);
                            }
                        }
                    }
                })
                .catch(error => {
                    console.error('Error fetching task status:', error);
                    // 如果不是任务不存在的错误，显示错误信息
                    if (!error.message.includes('不存在')) {
                        logContent.innerHTML += `<div class="alert alert-danger">获取任务状态失败: ${error.message}</div>`;
                    }
                });

            // 获取日志
            authenticatedFetch(`${API_URL}/training/${taskId}/logs`)
                .then(response => {
                    if (!response.ok) {
                        // 如果是404错误，表示任务不存在
                        if (response.status === 404) {
                            // 停止轮询
                            clearInterval(autoRefresh);
                            if (typeof PollingManager !== 'undefined') {
                                PollingManager.removePoll(`training_logs_${taskId}`);
                            }

                            // 显示错误信息
                            logContent.innerHTML = '<div class="alert alert-warning">该训练任务不存在或已被删除</div>';

                            // 隐藏所有按钮
                            refreshBtn.style.display = 'none';
                            tensorboardBtn.style.display = 'none';
                            stopBtn.style.display = 'none';

                            throw new Error('训练任务不存在或已被删除');
                        }
                        throw new Error('获取日志失败');
                    }
                    return response.json();
                })
                .then(data => {
                    logContent.textContent = data.logs || '暂无日志';
                    // 滚动到日志底部
                    logContent.scrollTop = logContent.scrollHeight;
                })
                .catch(error => {
                    console.error('Error fetching logs:', error);
                    // 如果不是任务不存在的错误，显示错误信息
                    if (!error.message.includes('不存在')) {
                        logContent.textContent = '获取日志失败';
                    }
                });
        }

        // 初始加载日志
        fetchLogs();

        // 每 5 秒自动刷新一次日志
        const autoRefresh = window.memoryManager.setInterval(fetchLogs, 5000);

        // 将定时器添加到轮询管理器
        if (typeof PollingManager !== 'undefined') {
            PollingManager.addPoll(`training_logs_${taskId}`, autoRefresh);
        }

        // 点击模态框外部关闭（在 modal 上监听，不污染 window.onclick）
        modal.onclick = (event) => {
            if (event.target === modal) {
                cleanup();
            }
        };
    }

    // 查看训练详情
    viewTrainingDetails(taskId) {
        // 创建一个模态框来显示训练详情
        const modal = this.createModal();

        // 创建模态框内容
        const modalContent = document.createElement('div');
        modalContent.className = 'modal-content modal-fixed-header';
        modalContent.style.backgroundColor = '#fefefe';
        modalContent.style.color = '#1f2937';
        modalContent.style.margin = '5% auto';
        modalContent.style.padding = '20px';
        modalContent.style.border = '1px solid #888';
        modalContent.style.width = '80%';
        modalContent.style.maxHeight = '80%';
        modalContent.style.position = 'relative';
        modalContent.style.display = 'flex';
        modalContent.style.flexDirection = 'column';
        modalContent.style.overflow = 'hidden';

        // 添加标题
        const title = document.createElement('h2');
        title.textContent = '训练任务详情';
        modalContent.appendChild(title);

        // 添加关闭按钮
        const closeBtn = document.createElement('span');
        closeBtn.textContent = '\u00D7';
        closeBtn.style.color = '#aaa';
        closeBtn.style.position = 'absolute';
        closeBtn.style.top = '10px';
        closeBtn.style.right = '15px';
        closeBtn.style.fontSize = '28px';
        closeBtn.style.fontWeight = 'bold';
        closeBtn.style.cursor = 'pointer';
        closeBtn.style.lineHeight = '1';
        closeBtn.onclick = function() {
            document.body.removeChild(modal);
        };
        modalContent.appendChild(closeBtn);

        // ===== 单页结构（tab2/tab3 已移到列表按钮，详情弹窗只保留基本信息）=====
        // 内容滚动区（头部固定，内容独立滚动）
        const scrollArea = document.createElement('div');
        scrollArea.className = 'modal-scroll-area';
        scrollArea.style.cssText = 'flex:1;overflow-y:auto;margin-top:15px;';
        modalContent.appendChild(scrollArea);

        // 添加详情内容区域
        const detailsContainer = document.createElement('div');
        detailsContainer.className = 'details-container';
        detailsContainer.style.marginBottom = '20px';
        detailsContainer.innerHTML = '<p>正在加载训练详情...</p>';
        scrollArea.appendChild(detailsContainer);

        // 添加进度监控区域
        const progressContainer = document.createElement('div');
        progressContainer.className = 'progress-container';
        progressContainer.style.marginBottom = '20px';
        scrollArea.appendChild(progressContainer);

        // 添加按钮容器
        const buttonContainer = document.createElement('div');
        buttonContainer.style.display = 'flex';
        buttonContainer.style.justifyContent = 'space-between';
        buttonContainer.style.marginTop = '15px';
        scrollArea.appendChild(buttonContainer);

        // 添加左侧按钮组
        const leftButtons = document.createElement('div');
        buttonContainer.appendChild(leftButtons);

        // 添加查看日志按钮
        const logsBtn = document.createElement('button');
        logsBtn.textContent = '查看日志';
        logsBtn.className = 'btn btn-secondary';
        logsBtn.style.marginRight = '10px';
        logsBtn.onclick = () => {
            this.viewTrainingLogs(taskId);
        };
        leftButtons.appendChild(logsBtn);

        // 添加TensorBoard按钮
        const tensorboardBtn = document.createElement('button');
        tensorboardBtn.textContent = '打开TensorBoard';
        tensorboardBtn.className = 'btn btn-info';
        tensorboardBtn.style.marginRight = '10px';
        tensorboardBtn.onclick = () => {
            this.openTensorBoard(taskId);
        };
        leftButtons.appendChild(tensorboardBtn);

        // 添加停止训练按钮
        const stopBtn = document.createElement('button');
        stopBtn.textContent = '停止训练';
        stopBtn.className = 'btn btn-danger';
        stopBtn.style.marginRight = '10px';
        stopBtn.onclick = async () => {
            if (await showConfirm('确定要停止训练吗？这将终止当前的训练过程。')) {
                this.stopTraining(taskId);
                document.body.removeChild(modal);
            }
        };
        leftButtons.appendChild(stopBtn);

        // 添加右侧按钮组
        const rightButtons = document.createElement('div');
        buttonContainer.appendChild(rightButtons);

        // 添加关闭按钮
        const closeButton = document.createElement('button');
        closeButton.textContent = '关闭';
        closeButton.className = 'btn btn-secondary';
        closeButton.onclick = function() {
            document.body.removeChild(modal);
        };
        rightButtons.appendChild(closeButton);

        // 将模态框添加到文档中
        modal.appendChild(modalContent);
        document.body.appendChild(modal);

        // 获取训练任务详情
        authenticatedFetch(`${API_URL}/training/${taskId}`)
            .then(response => {
                if (!response.ok) {
                    throw new Error('获取训练任务详情失败');
                }
                return response.json();
            })
            .then(task => {
                // 根据任务状态显示/隐藏停止按钮
                if (task.status === 'training' || task.status === 'running' ||
                    task.status === 'pending' || task.status === 'downloading_model') {
                    stopBtn.style.display = 'inline-block';
                } else {
                    stopBtn.style.display = 'none';
                }

                // 构建详情HTML
                let detailsHtml = `
                    <div class="card mb-4">
                        <div class="card-header">基本信息</div>
                        <div class="card-body">
                            <table class="table table-striped table-hover">
                                <tr>
                                    <th>任务ID</th>
                                    <td>${task.id}</td>
                                </tr>
                                <tr>
                                    <th>状态</th>
                                    <td><span class="badge ${this.getStatusBadgeClass(task.status)}" id="detail-status-badge">${this.getStatusText(task.status)}</span>
                                        <span id="training-progress" style="margin-left:10px;color:#6b7280;"></span></td>
                                </tr>
                                <tr>
                                    <th>数据集</th>
                                    <td>${this.getStatusText(task.dataset_id)}</td>
                                </tr>
                                <tr>
                                    <th>模型</th>
                                    <td>${this.getStatusText(task.model_id)}</td>
                                </tr>
                                <tr>
                                    <th>开始时间</th>
                                    <td>${task.start_time ? new Date(task.start_time).toLocaleString() : '-'}</td>
                                </tr>
                                <tr>
                                    <th>结束时间</th>
                                    <td>${task.end_time ? new Date(task.end_time).toLocaleString() : '-'}</td>
                                </tr>
                            </table>
                        </div>
                    </div>
                `;

                // 添加训练参数信息
                if (task.parameters) {
                    detailsHtml += `
                        <div class="card mb-4">
                            <div class="card-header">训练参数</div>
                            <div class="card-body">
                                <table class="table table-striped table-hover">
                    `;

                    for (const [key, value] of Object.entries(task.parameters)) {
                        if (key !== 'error') { // 不显示错误信息
                            detailsHtml += `
                                <tr>
                                    <th>${key}</th>
                                    <td>${JSON.stringify(value)}</td>
                                </tr>
                            `;
                        }
                    }

                    detailsHtml += `
                                </table>
                            </div>
                        </div>
                    `;
                }

                // 显示详情
                detailsContainer.innerHTML = detailsHtml;

                // 加载训练进度（已执行轮数 / 总轮数）
                this._updateTrainingProgress(taskId);

                // 如果训练正在进行，每5秒刷新一次状态
                if (task.status === 'training' || task.status === 'running' ||
                    task.status === 'pending' || task.status === 'downloading_model') {
                    const statusRefresh = window.memoryManager.setInterval(() => {
                        authenticatedFetch(`${API_URL}/training/${taskId}`)
                            .then(response => response.json())
                            .then(updatedTask => {
                                // 更新状态
                                const statusCell = detailsContainer.querySelector('span.badge');
                                if (statusCell) {
                                    statusCell.className = `badge ${this.getStatusBadgeClass(updatedTask.status)}`;
                                    statusCell.textContent = this.getStatusText(updatedTask.status);
                                }

                                // 更新训练进度（已执行轮数）
                                this._updateTrainingProgress(taskId);

                                // 更新结束时间
                                if (updatedTask.end_time) {
                                    const endTimeCell = detailsContainer.querySelectorAll('td')[5]; // 第6个单元格是结束时间
                                    if (endTimeCell) {
                                        endTimeCell.textContent = new Date(updatedTask.end_time).toLocaleString();
                                    }
                                }

                                // 如果状态变为非运行状态，停止刷新并隐藏停止按钮
                                if (updatedTask.status !== 'training' && updatedTask.status !== 'running' &&
                                    updatedTask.status !== 'pending' && updatedTask.status !== 'downloading_model') {
                                    window.memoryManager.clearInterval(statusRefresh);
                                    stopBtn.style.display = 'none';
                                }
                            })
                            .catch(error => {
                                console.error('Error updating task status:', error);
                                // 在错误情况下停止刷新
                                window.memoryManager.clearInterval(statusRefresh);
                            });
                    }, 5000);

                    // 当模态框关闭时清除定时器
                    modal.addEventListener('remove', function() {
                        window.memoryManager.clearInterval(statusRefresh);
                    });

                    // 点击模态框外部关闭时清除定时器
                    window.onclick = (event) => {
                        if (event.target === modal) {
                            document.body.removeChild(modal);
                            window.memoryManager.clearInterval(statusRefresh);
                        }
                    };
                }
            })
            .catch(error => {
                console.error('Error fetching training details:', error);
                detailsContainer.innerHTML = `<div class="alert alert-danger">获取训练详情失败: ${error.message}</div>`;
            });
    }

    // 更新训练进度显示（已执行轮数 / 目标轮数）
    // 轮数来源：/metrics 返回的 epochs 数组长度（results.csv 逐行 append，训练中即已完成轮数）
    _updateTrainingProgress(taskId) {
        const progressSpan = document.getElementById('training-progress');
        if (!progressSpan) return;
        authenticatedFetch(`${API_URL}/training/${taskId}/metrics`)
            .then(response => response.json())
            .then(data => {
                if (!data || !data.available || !data.epochs || data.epochs.length === 0) {
                    progressSpan.textContent = '';
                    return;
                }
                const done = data.epochs.length;
                // 目标轮数从任务参数取（若拿不到则不显示目标）
                const taskInfo = document.getElementById('detail-status-badge');
                progressSpan.textContent = `（已执行 ${done} 轮）`;
            })
            .catch(() => {
                progressSpan.textContent = '';
            });
    }

    // ===== Tab 2: 训练指标曲线渲染 =====
    // 在传入的容器中渲染 results.csv 指标曲线 + results.png / confusion_matrix.png / val_batch 预测图。
    // 状态无关：completed 全量解析；training/running 尽力解析；其它状态显示不可用提示（由后端 /metrics 返回 available 字段）。
    async _renderMetricsTab(container, taskId) {
        try {
            const resp = await authenticatedFetch(`${API_URL}/training/${taskId}/metrics`);
            if (!resp.ok) {
                const errText = await resp.text();
                container.innerHTML = `<div class="alert alert-warning">指标加载失败 (${resp.status}): ${errText}</div>`;
                return;
            }
            const data = await resp.json();

            // 不可用状态：仅显示原因
            if (!data.available) {
                const reason = data.reason || '当前状态暂无指标数据';
                container.innerHTML = `
                    <div class="card mb-4">
                        <div class="card-header">训练指标</div>
                        <div class="card-body text-muted">${reason}</div>
                    </div>`;
                return;
            }

            // 确保 Chart.js 可用
            const ChartLib = await this.loadChartJs();

            // 构建指标卡片
            let html = `
                <div class="card mb-4">
                    <div class="card-header">训练指标曲线（来自 results.csv）</div>
                    <div class="card-body">
                        <p class="text-muted small">共 ${data.epochs.length} 个 epoch</p>
                        <div style="display:flex;flex-wrap:wrap;gap:20px;">
                            <div style="flex:1;min-width:320px;">
                                <h6 class="text-center">Loss</h6>
                                <canvas id="metrics-loss-chart-${taskId}" height="200"></canvas>
                            </div>
                            <div style="flex:1;min-width:320px;">
                                <h6 class="text-center">mAP</h6>
                                <canvas id="metrics-map-chart-${taskId}" height="200"></canvas>
                            </div>
                        </div>
                    </div>
                </div>
                <div class="card mb-4">
                    <div class="card-header" style="cursor:pointer;display:flex;justify-content:space-between;align-items:center;" data-toggle-target="metrics-artifacts-${taskId}">
                        <span>训练产物图</span>
                        <span class="chevron">▶</span>
                    </div>
                    <div class="card-body" id="metrics-artifacts-${taskId}" style="display:none;"></div>
                </div>`;
            container.innerHTML = html;

            // 绑定可收缩卡片头部点击
            container.querySelectorAll('[data-toggle-target]').forEach(h => {
                h.addEventListener('click', function() {
                    const target = document.getElementById(this.dataset.toggleTarget);
                    if (!target) return;
                    const hidden = target.style.display === 'none';
                    target.style.display = hidden ? '' : 'none';
                    const chevron = this.querySelector('.chevron');
                    if (chevron) chevron.textContent = hidden ? '▼' : '▶';
                });
            });

            // 绘制 Loss 曲线（box/cls/dfl）
            if (ChartLib) {
                const lossCanvas = document.getElementById(`metrics-loss-chart-${taskId}`);
                if (lossCanvas) {
                    new ChartLib(lossCanvas.getContext('2d'), {
                        type: 'line',
                        data: {
                            labels: data.epochs,
                            datasets: [
                                { label: 'box_loss', data: data.box_loss, borderColor: '#dc3545', fill: false, tension: 0.1 },
                                { label: 'cls_loss', data: data.cls_loss, borderColor: '#ffc107', fill: false, tension: 0.1 },
                                { label: 'dfl_loss', data: data.dfl_loss, borderColor: '#17a2b8', fill: false, tension: 0.1 }
                            ]
                        },
                        options: { responsive: true, scales: { x: { title: { display: true, text: 'epoch' } } } }
                    });
                }
                // 绘制 mAP 曲线（mAP50 / mAP50-95 / precision / recall）
                const mapCanvas = document.getElementById(`metrics-map-chart-${taskId}`);
                if (mapCanvas) {
                    new ChartLib(mapCanvas.getContext('2d'), {
                        type: 'line',
                        data: {
                            labels: data.epochs,
                            datasets: [
                                { label: 'mAP50', data: data.mAP50, borderColor: '#28a745', fill: false, tension: 0.1 },
                                { label: 'mAP50-95', data: data.mAP50_95, borderColor: '#007bff', fill: false, tension: 0.1 },
                                { label: 'precision', data: data.precision, borderColor: '#6610f2', fill: false, tension: 0.1 },
                                { label: 'recall', data: data.recall, borderColor: '#fd7e14', fill: false, tension: 0.1 }
                            ]
                        },
                        options: { responsive: true, scales: { x: { title: { display: true, text: 'epoch' } } } }
                    });
                }
            }

            // 加载产物图（results.png / confusion_matrix.png / val_batch 预测图）
            // 直接生成 <img> 标签，让浏览器自行 GET；缺失的通过 onerror 静默移除
            // （FastAPI @router.get 不响应 HEAD 请求，HEAD 探测会拿到 405，故改用此方案）
            const artifactsBox = document.getElementById(`metrics-artifacts-${taskId}`);
            const artifactNames = ['results.png', 'confusion_matrix.png', 'val_batch0_pred.jpg', 'val_batch1_pred.jpg', 'val_batch2_pred.jpg'];
            if (artifactsBox) {
                artifactsBox.innerHTML = '<p class="text-muted small">正在加载产物图...</p>';
                const placeholder = artifactsBox.querySelector('p');
                let successCount = 0;
                let finishedCount = 0;
                const total = artifactNames.length;
                artifactNames.forEach(name => {
                    const img = document.createElement('img');
                    img.src = this.appendToken(`${API_URL}/training/${taskId}/artifact/${name}`);
                    img.alt = name;
                    img.style.maxWidth = '100%';
                    img.style.marginTop = '10px';
                    img.style.border = '1px solid #dee2e6';
                    img.style.borderRadius = '4px';
                    img.style.display = 'none';  // 加载成功后才显示
                    img.onload = () => {
                        img.style.display = 'block';
                        successCount++;
                        finishedCount++;
                        if (placeholder && placeholder.parentNode) placeholder.remove();
                    };
                    img.onerror = () => {
                        img.remove();
                        finishedCount++;
                        // 全部请求都结束且一个都没成功 -> 显示"暂无训练产物图"
                        if (finishedCount === total && successCount === 0) {
                            artifactsBox.innerHTML = '<p class="text-muted">暂无训练产物图</p>';
                        }
                    };
                    artifactsBox.appendChild(img);
                });
            }

            // ===== 训练解读卡片 =====
            // 纯前端逻辑：用已解析的 data 计算进度/Loss 下降/mAP 提升/一句话建议
            this._renderInterpretationCard(container, data);
        } catch (error) {
            container.innerHTML = `<div class="alert alert-warning">指标加载异常: ${error.message}</div>`;
        }
    }

    // 训练解读卡片：根据 metrics 数据计算并渲染解读文本
    _renderInterpretationCard(container, data) {
        const epochs = data.epochs || [];
        const total = epochs.length;

        // 移除已有解读卡片（避免重复）
        const existing = container.querySelector('.interpretation-card');
        if (existing) existing.remove();

        const card = document.createElement('div');
        card.className = 'card mb-4 interpretation-card';
        card.style.marginTop = '20px';

        // 可收缩卡片：header 点击切换 body 显示，默认展开
        const bodyId = `interpretation-body-${Date.now()}`;
        const header = document.createElement('div');
        header.className = 'card-header';
        header.style.cssText = 'cursor:pointer;display:flex;justify-content:space-between;align-items:center;';
        header.dataset.toggleTarget = bodyId;
        header.innerHTML = '<span>训练解读</span><span class="chevron">▶</span>';
        header.addEventListener('click', function() {
            const target = document.getElementById(this.dataset.toggleTarget);
            if (!target) return;
            const hidden = target.style.display === 'none';
            target.style.display = hidden ? '' : 'none';
            const chevron = this.querySelector('.chevron');
            if (chevron) chevron.textContent = hidden ? '▼' : '▶';
        });
        card.appendChild(header);

        const body = document.createElement('div');
        body.className = 'card-body';
        body.id = bodyId;
        body.style.display = 'none';  // 默认收缩

        let html = '';

        if (!data.available || total === 0) {
            html += '<p class="text-muted">暂无足够数据用于解读</p>';
            body.innerHTML = html;
            card.appendChild(body);
            container.appendChild(card);
            return;
        }

        const last = total - 1;

        // 1. 已训练轮次
        html += `<p><strong>已训练轮次：</strong>${total} 轮</p>`;

        // 辅助函数：生成单个指标的变化描述（首->末 + 近10轮）
        // 参数：arr 数据数组，lowerBetter=true 表示越低越好（loss 类），false 表示越高越好（mAP 类）
        const buildMetricNarrative = (arr, lowerBetter) => {
            const valid = arr.filter(v => v !== null && v !== undefined);
            if (valid.length < 2) return null;

            const first = arr[0];
            const lastVal = arr[last];
            const deltaPct = first !== 0 ? (Math.abs(lastVal - first) / Math.abs(first) * 100).toFixed(1) : '0.0';
            // 近 10 轮变化
            const recentStart = Math.max(0, total - 10);
            const recent = arr.slice(recentStart).filter(v => v !== null && v !== undefined);
            let recentPct = '0.0';
            if (recent.length >= 2 && recent[0] !== 0) {
                recentPct = (Math.abs(recent[0] - recent[recent.length - 1]) / Math.abs(recent[0]) * 100).toFixed(1);
            }
            // 最优值
            const bestVal = lowerBetter ? Math.min(...valid) : Math.max(...valid);
            const bestEpoch = arr.indexOf(bestVal) + 1;

            // 方向判定
            const improved = lowerBetter ? (lastVal < first) : (lastVal > first);
            const direction = improved ? (lowerBetter ? '下降' : '上升') : (lowerBetter ? '上升' : '下降');

            return { first, lastVal, deltaPct, recentPct, bestVal, bestEpoch, direction, improved };
        };

        // 辅助函数：渲染单个指标（名称+数据+总结为一段，含义说明放在名称悬浮提示）
        const renderMetric = (m, lowerBetter) => {
            const arr = data[m.key] || [];
            const n = buildMetricNarrative(arr, lowerBetter);
            // 指标含义说明放入名称的悬浮提示（Bootstrap tooltip，不可用时浏览器原生 title）
            let text = `<strong data-bs-toggle="tooltip" data-bs-placement="top" title="${m.desc}">${m.name}</strong>：`;
            if (!n) {
                text += ' 当前数据不足，暂无变化分析。';
                return `<p>${text}</p>`;
            }
            text += ` 第 1 轮到第 ${total} 轮从 ${n.first.toFixed(4)} ${n.direction}至 ${n.lastVal.toFixed(4)}（${n.direction} ${n.deltaPct}%），近 10 轮 ${n.direction} ${n.recentPct}%`;
            if (n.bestEpoch === total) {
                text += '，当前为最优值。';
            } else {
                text += `，最优 ${n.bestVal.toFixed(4)} 出现在第 ${n.bestEpoch} 轮。`;
            }
            // 口语化总结
            if (lowerBetter) {
                if (n.improved) {
                    text += parseFloat(n.recentPct) < 2
                        ? ` ${m.name} 还在下降但已趋缓，接近收敛。`
                        : ` ${m.name} 持续下降，模型画的框越来越准了。`;
                } else {
                    text += ` ${m.name} 不降反升，训练可能发散，考虑降低学习率。`;
                }
            } else {
                if (n.improved) {
                    text += parseFloat(n.recentPct) < 2
                        ? ` ${m.name} 提升已趋缓，接近天花板。`
                        : ` ${m.name} 持续提升，模型越来越准。`;
                } else {
                    text += ` ${m.name} 有所回落，可能开始过拟合，注意观察。`;
                }
            }
            return `<p>${text}</p>`;
        };

        // ===== Loss 类指标（越低越好）=====
        const lossMetrics = [
            { key: 'box_loss', name: 'box_loss', desc: '负责画出物体的边界框（Bounding Box）。它计算预测出的框和真实正确的框之间的距离误差。也就是看模型画的框是不是严丝合缝地贴着物体边缘。' },
            { key: 'cls_loss', name: 'cls_loss', desc: '负责判断框里是什么物体（分类）。它计算模型预测的类别和真实标签之间的误差。也就是看模型认不认得框里的东西是猫是狗还是车。' },
            { key: 'dfl_loss', name: 'dfl_loss', desc: '负责微调边界框的边缘精度（Distribution Focal Loss）。它让模型更精细地回归框的边缘位置，让框贴得更紧。box_loss 管框的大致位置，dfl_loss 管框的边缘细节。' }
        ];

        for (const m of lossMetrics) {
            html += renderMetric(m, true);
        }

        // ===== mAP 类指标（越高越好）=====
        const mapMetrics = [
            { key: 'mAP50', name: 'mAP50', desc: '在 IoU=0.5 阈值下的平均精度。IoU=0.5 意味着预测框和真实框重合度超过 50% 就算检测正确。这是最宽松的标准下的检测精度，反映模型"大概能找到物体"的能力。' },
            { key: 'mAP50_95', name: 'mAP50-95', desc: '在 IoU 从 0.5 到 0.95（每 0.05 一档）的平均精度。这是更严格的标准--框要画得很贴合才算对。它反映模型"框画得准不准"的精细能力，比 mAP50 更能体现真实水平。' },
            { key: 'precision', name: 'precision', desc: '精确率：模型预测为正的样本中，真正是正的比例。通俗说"模型说有的，里面有多少真的是有"。高 precision = 误报少（模型不会瞎报）。' },
            { key: 'recall', name: 'recall', desc: '召回率：真实的正样本中，被模型找出来的比例。通俗说"实际有的，模型找到了多少"。高 recall = 漏检少（模型不会漏报）。' }
        ];

        for (const m of mapMetrics) {
            html += renderMetric(m, false);
        }

        // ===== 优化建议 =====
        let advice = '';
        const boxLoss = data.box_loss || [];
        const map50 = data.mAP50 || [];
        const recentMap = (map50 || []).slice(Math.max(0, total - 10)).filter(v => v !== null && v !== undefined);
        const lastBoxLoss = boxLoss.length >= 1 ? boxLoss[last] : null;
        const firstBoxLoss = boxLoss.length >= 1 ? boxLoss[0] : null;
        const lastMapVal = map50.length >= 1 ? map50[last] : null;

        if (firstBoxLoss !== null && lastBoxLoss !== null && lastBoxLoss > firstBoxLoss) {
            advice = '⚠️ 训练损失不降反升，可能学习率过大导致发散，建议降低 lr0（如 0.001）后重新训练';
        } else if (total < 10) {
            advice = '⏳ 训练刚开始，数据不足以下结论，请等待至少 10 轮后再看解读';
        } else if (recentMap.length >= 5) {
            const recentMax = Math.max(...recentMap);
            const recentMin = Math.min(...recentMap);
            const recentFluctuation = recentMax - recentMin;
            if (recentFluctuation < 0.01 && total > 20) {
                advice = '✅ mAP 已趋于平稳，模型接近收敛，可停止训练或进行迭代训练精调';
            } else if (lastMapVal !== null && lastMapVal < 0.5) {
                advice = '📉 mAP 偏低，可能欠拟合或数据/标注质量问题，建议增加 epochs 或检查数据集';
            } else {
                advice = '📈 训练正常进行中，mAP 仍在提升，建议继续训练直到曲线平稳';
            }
        } else {
            advice = '📈 训练进行中，请继续观察曲线变化';
        }
        html += `<hr><p><strong>优化建议：</strong>${advice}</p>`;

        body.innerHTML = html;
        card.appendChild(body);
        container.appendChild(card);

        // 初始化 Bootstrap tooltip（动态插入的元素需手动初始化；bootstrap 未加载时退化用浏览器原生 title）
        // 使用自定义 class 提高 z-index，避免被自定义 modal（z-index 9999）遮挡
        if (window.bootstrap && window.bootstrap.Tooltip) {
            if (!document.getElementById('metrics-tooltip-style')) {
                const style = document.createElement('style');
                style.id = 'metrics-tooltip-style';
                style.textContent = `
.metrics-tooltip { z-index: 99999 !important; }
.metrics-tooltip .tooltip-inner { max-width: 400px; text-align: left; }
`;
                document.head.appendChild(style);
            }
            body.querySelectorAll('[data-bs-toggle="tooltip"]').forEach(el => {
                new window.bootstrap.Tooltip(el, { customClass: 'metrics-tooltip' });
            });
        }
    }

    // ===== Tab 3: 迭代训练表单 =====
    // 渲染迭代训练表单到传入容器（详情弹窗的第三个 tab），预填父任务参数，POST /iterate 创建并启动子任务。
    // parentModal 用于提交成功后关闭整个详情弹窗。
    _renderIterateTab(container, taskId, parentModal) {
        container.innerHTML = '<p class="text-muted">正在加载父任务参数...</p>';

        // 拉取父任务详情以预填参数
        authenticatedFetch(`${API_URL}/training/${taskId}`)
            .then(r => {
                if (!r.ok) throw new Error('获取父任务详情失败');
                return r.json();
            })
            .then(task => {
                // 非已完成任务：显示提示，禁用迭代
                if (task.status !== 'completed') {
                    container.innerHTML = `
                        <div class="alert alert-warning">
                            仅已完成的训练任务可进行迭代训练。当前任务状态：<strong>${this.getStatusText(task.status)}</strong>
                        </div>`;
                    return;
                }
                const params = task.parameters || {};
                const p = (k, d) => (params[k] !== undefined && params[k] !== null) ? params[k] : d;
                container.innerHTML = `
                    <div class="alert alert-info">
                        基于任务 <strong>${task.name}</strong> 的权重 <code>${task.base_weights || '(父任务 best.pt)'}</code> 进行迭代训练。
                        子任务将继承父任务参数，下方可覆盖。
                    </div>
                    <div class="mb-3">
                        <label class="form-label">epochs（训练轮数）</label>
                        <input type="number" class="form-control" id="iterate-epochs" value="${p('epochs', 100)}" min="1">
                    </div>
                    <div class="mb-3">
                        <label class="form-label">batch_size（批大小）</label>
                        <input type="number" class="form-control" id="iterate-batch" value="${p('batch_size', 16)}" min="1">
                    </div>
                    <div class="mb-3">
                        <label class="form-label">img_size（图像尺寸）</label>
                        <input type="number" class="form-control" id="iterate-imgsz" value="${p('img_size', 640)}" min="32">
                    </div>
                    <div class="mb-3">
                        <label class="form-label">lr0（初始学习率）</label>
                        <input type="number" step="0.0001" class="form-control" id="iterate-lr0" value="${p('lr0', 0.01)}">
                    </div>
                    <div class="mb-3">
                        <label class="form-label">rect（矩形训练 0/1）</label>
                        <input type="number" class="form-control" id="iterate-rect" value="${p('rect', 0)}" min="0" max="1">
                    </div>
                    <button class="btn btn-success" id="iterate-submit-btn">创建并启动迭代训练</button>
                `;

                document.getElementById('iterate-submit-btn').onclick = async () => {
                    const body = {
                        epochs: parseInt(document.getElementById('iterate-epochs').value, 10),
                        batch_size: parseInt(document.getElementById('iterate-batch').value, 10),
                        img_size: parseInt(document.getElementById('iterate-imgsz').value, 10),
                        lr0: parseFloat(document.getElementById('iterate-lr0').value),
                        rect: parseInt(document.getElementById('iterate-rect').value, 10)
                    };
                    // 过滤 NaN
                    Object.keys(body).forEach(k => { if (isNaN(body[k])) delete body[k]; });
                    try {
                        const resp = await authenticatedFetch(`${API_URL}/training/${taskId}/iterate`, {
                            method: 'POST',
                            headers: { 'Content-Type': 'application/json' },
                            body: JSON.stringify(body)
                        });
                        if (!resp.ok) {
                            // 解析后端错误：FastAPI HTTPException 返回 {"detail": "..."}
                            let errMsg = `迭代训练创建失败 (HTTP ${resp.status})`;
                            try {
                                const errJson = JSON.parse(await resp.text());
                                if (errJson && errJson.detail) {
                                    errMsg = errJson.detail;
                                }
                            } catch (_) {
                                // 非 JSON 响应，保留默认消息
                            }
                            showAlert(errMsg, 'danger');
                            return;
                        }
                        const childTask = await resp.json();
                        showAlert(`迭代训练已创建并启动：${childTask.name}`, 'success');
                        // 关闭详情弹窗并刷新列表
                        if (parentModal && document.body.contains(parentModal)) {
                            document.body.removeChild(parentModal);
                        }
                        this.loadTrainingTasks();
                    } catch (e) {
                        showAlert(`迭代训练请求异常: ${e.message}`, 'danger');
                    }
                };
            })
            .catch(error => {
                container.innerHTML = `<div class="alert alert-danger">加载父任务参数失败: ${error.message}</div>`;
            });
    }

    // ===== T12: 迭代谱系对比 =====
    // 拉取 /training/{taskId}/lineage，绘制各代 mAP50/mAP50-95 折线 + 参数差异表，最优轮次高亮绿色。
    async showLineageCompare(taskId) {
        const modal = this.createModal();
        const modalContent = document.createElement('div');
        modalContent.className = 'modal-content modal-fixed-header';
        modalContent.style.backgroundColor = '#fefefe';
        modalContent.style.color = '#1f2937';
        modalContent.style.margin = '5% auto';
        modalContent.style.padding = '20px';
        modalContent.style.border = '1px solid #888';
        modalContent.style.width = '80%';
        modalContent.style.maxHeight = '85%';
        modalContent.style.position = 'relative';
        modalContent.style.display = 'flex';
        modalContent.style.flexDirection = 'column';
        modalContent.style.overflow = 'hidden';

        const title = document.createElement('h2');
        title.textContent = '迭代谱系对比';
        modalContent.appendChild(title);

        const closeBtn = document.createElement('span');
        closeBtn.textContent = '\u00D7';
        closeBtn.style.color = '#aaa';
        closeBtn.style.position = 'absolute';
        closeBtn.style.top = '10px';
        closeBtn.style.right = '15px';
        closeBtn.style.fontSize = '28px';
        closeBtn.style.fontWeight = 'bold';
        closeBtn.style.cursor = 'pointer';
        closeBtn.style.lineHeight = '1';
        closeBtn.onclick = () => document.body.removeChild(modal);
        modalContent.appendChild(closeBtn);

        const content = document.createElement('div');
        content.className = 'modal-scroll-area';
        content.style.cssText = 'flex:1;overflow-y:auto;margin-top:15px;';
        content.innerHTML = '<p class="text-muted">正在加载迭代谱系...</p>';
        modalContent.appendChild(content);

        modal.appendChild(modalContent);
        document.body.appendChild(modal);
        window.onclick = (event) => { if (event.target === modal) document.body.removeChild(modal); };

        try {
            const resp = await authenticatedFetch(`${API_URL}/training/${taskId}/lineage`);
            if (!resp.ok) {
                const errText = await resp.text();
                content.innerHTML = `<div class="alert alert-danger">加载谱系失败 (${resp.status}): ${errText}</div>`;
                return;
            }
            const data = await resp.json();
            const lineage = data.lineage || [];

            if (lineage.length === 0) {
                content.innerHTML = '<div class="alert alert-warning">未找到迭代谱系数据</div>';
                return;
            }

            // 找出 mAP50-95 最优轮次
            let bestIdx = -1;
            let bestMap = -1;
            lineage.forEach((node, i) => {
                const v = node.mAP50_95;
                if (typeof v === 'number' && v > bestMap) {
                    bestMap = v;
                    bestIdx = i;
                }
            });

            const ChartLib = await this.loadChartJs();

            // 参数差异表：收集所有节点的参数键，逐列对比
            const allKeys = new Set();
            lineage.forEach(n => { if (n.params) Object.keys(n.params).forEach(k => allKeys.add(k)); });
            const keys = Array.from(allKeys).sort();

            let html = `
                <div class="card mb-4">
                    <div class="card-header">迭代谱系（共 ${lineage.length} 代${data.lineage_truncated ? '，已截断' : ''}）</div>
                    <div class="card-body">
                        <div style="display:flex;flex-wrap:wrap;gap:20px;">
                            <div style="flex:1;min-width:400px;">
                                <h6 class="text-center">mAP50 / mAP50-95 各代对比</h6>
                                <canvas id="lineage-chart-${taskId}" height="220"></canvas>
                            </div>
                        </div>
                    </div>
                </div>
                <div class="card mb-4">
                    <div class="card-header">参数差异对比</div>
                    <div class="card-body" style="overflow-x:auto;">
                        <table class="table table-striped table-hover table-sm">
                            <thead>
                                <tr>
                                    <th>参数</th>
                                    ${lineage.map(n => `<th>迭代${n.iteration}${bestIdx === lineage.indexOf(n) ? ' <span class="badge bg-success">最优</span>' : ''}</th>`).join('')}
                                </tr>
                            </thead>
                            <tbody>`;
            // 第一行：任务名 + 状态
            html += `<tr><th>任务名</th>${lineage.map(n => `<td>${n.name}</td>`).join('')}</tr>`;
            html += `<tr><th>状态</th>${lineage.map(n => `<td><span class="badge ${this.getStatusBadgeClass(n.status)}">${this.getStatusText(n.status)}</span></td>`).join('')}</tr>`;
            html += `<tr><th>mAP50</th>${lineage.map(n => `<td>${n.mAP50 !== null && n.mAP50 !== undefined ? n.mAP50.toFixed(4) : '-'}</td>`).join('')}</tr>`;
            html += `<tr><th>mAP50-95</th>${lineage.map(n => `<td>${n.mAP50_95 !== null && n.mAP50_95 !== undefined ? n.mAP50_95.toFixed(4) : '-'}</td>`).join('')}</tr>`;
            keys.forEach(k => {
                html += `<tr><th>${k}</th>${lineage.map(n => {
                    const v = n.params ? n.params[k] : undefined;
                    return `<td>${v !== undefined ? JSON.stringify(v) : '-'}</td>`;
                }).join('')}</tr>`;
            });
            html += `</tbody></table></div></div>`;
            content.innerHTML = html;

            // 绘制各代 mAP 对比柱状图
            if (ChartLib) {
                const canvas = document.getElementById(`lineage-chart-${taskId}`);
                if (canvas) {
                    const labels = lineage.map(n => `迭代${n.iteration}`);
                    const map50 = lineage.map(n => n.mAP50 ?? null);
                    const map5095 = lineage.map(n => n.mAP50_95 ?? null);
                    // 最优轮次背景色高亮
                    const bgColors = lineage.map((_, i) => i === bestIdx ? 'rgba(40,167,69,0.5)' : 'rgba(0,123,255,0.3)');
                    const bgColors95 = lineage.map((_, i) => i === bestIdx ? 'rgba(40,167,69,0.7)' : 'rgba(102,16,242,0.3)');
                    new ChartLib(canvas.getContext('2d'), {
                        type: 'bar',
                        data: {
                            labels: labels,
                            datasets: [
                                { label: 'mAP50', data: map50, backgroundColor: bgColors, borderColor: '#28a745', borderWidth: 1 },
                                { label: 'mAP50-95', data: map5095, backgroundColor: bgColors95, borderColor: '#007bff', borderWidth: 1 }
                            ]
                        },
                        options: { responsive: true, scales: { y: { beginAtZero: true, title: { display: true, text: 'mAP' } } } }
                    });
                }
            }
        } catch (error) {
            content.innerHTML = `<div class="alert alert-danger">加载谱系异常: ${error.message}</div>`;
        }
    }

    // ===== 训练指标曲线总页面 =====
    // 全屏大弹窗：多代 mAP/Loss 曲线叠加 + 耗时/性价比表 + 轮次列表。
    // 点击某轮次 -> 内容区切换为单轮指标曲线（复用 _renderMetricsTab）+ 返回总览按钮。
    async showMetricsOverview(taskId) {
        const modal = this.createModal();
        const modalContent = document.createElement('div');
        modalContent.className = 'modal-content modal-fixed-header';
        modalContent.style.cssText = 'background-color:#fefefe;color:#1f2937;margin:2% auto;padding:20px;border:1px solid #888;width:92%;max-height:92%;position:relative;display:flex;flex-direction:column;overflow:hidden;';

        // 标题 + 返回按钮
        const header = document.createElement('div');
        header.style.cssText = 'display:flex;align-items:center;gap:10px;margin-bottom:10px;';
        const backBtn = document.createElement('button');
        backBtn.textContent = '← 返回总览';
        backBtn.className = 'btn btn-sm btn-secondary';
        backBtn.style.display = 'none';
        const title = document.createElement('h2');
        title.style.cssText = 'margin:0;flex:1;';
        title.textContent = '训练指标曲线（多代对比）';
        header.appendChild(backBtn);
        header.appendChild(title);
        modalContent.appendChild(header);

        // 关闭按钮
        const closeBtn = document.createElement('span');
        closeBtn.textContent = '\u00D7';
        closeBtn.style.cssText = 'color:#aaa;position:absolute;top:10px;right:15px;font-size:28px;font-weight:bold;cursor:pointer;line-height:1;';
        closeBtn.onclick = () => document.body.removeChild(modal);
        modalContent.appendChild(closeBtn);

        // 内容区
        const content = document.createElement('div');
        content.className = 'modal-scroll-area';
        content.style.cssText = 'flex:1;overflow-y:auto;margin-top:15px;';
        content.innerHTML = '<p class="text-muted">正在加载训练指标...</p>';
        modalContent.appendChild(content);

        modal.appendChild(modalContent);
        document.body.appendChild(modal);
        modal.onclick = (event) => { if (event.target === modal) document.body.removeChild(modal); };

        const renderOverview = async () => {
            backBtn.style.display = 'none';
            title.textContent = '训练指标曲线（多代对比）';
            content.innerHTML = '<p class="text-muted">正在加载训练指标...</p>';
            try {
                const resp = await authenticatedFetch(`${API_URL}/training/${taskId}/compare`);
                if (!resp.ok) {
                    content.innerHTML = `<div class="alert alert-danger">加载对比数据失败 (${resp.status})</div>`;
                    return;
                }
                const data = await resp.json();
                const lineage = data.lineage || [];
                if (lineage.length === 0) {
                    content.innerHTML = '<div class="alert alert-warning">无可用谱系数据</div>';
                    return;
                }

                const ChartLib = await this.loadChartJs();

                // 1. 多代 mAP + Loss 叠加折线图（左右一行布局）
                let html = `
                    <div style="display:flex;flex-wrap:wrap;gap:20px;">
                        <div class="card mb-4" style="flex:1;min-width:320px;">
                            <div class="card-header">多代 mAP 对比（随 epoch 变化）</div>
                            <div class="card-body">
                                <canvas id="overview-map-chart" height="220"></canvas>
                            </div>
                        </div>
                        <div class="card mb-4" style="flex:1;min-width:320px;">
                            <div class="card-header">多代 Loss 对比（随 epoch 变化）</div>
                            <div class="card-body">
                                <canvas id="overview-loss-chart" height="220"></canvas>
                            </div>
                        </div>
                    </div>
                    <div class="card mb-4">
                        <div class="card-header">轮次列表（点击进入该轮详情）</div>
                        <div class="card-body" style="overflow-x:auto;">
                            <table class="table table-striped table-hover table-sm" id="overview-round-table">
                                <thead><tr>
                                    <th>轮次</th><th>名称</th><th>状态</th>
                                    <th>mAP50</th><th>mAP50-95</th>
                                    <th>训练耗时</th><th>单轮耗时</th>
                                </tr></thead>
                                <tbody></tbody>
                            </table>
                        </div>
                    </div>`;
                content.innerHTML = html;

                // 2. 填充轮次列表 + 计算耗时
                const tbody = content.querySelector('#overview-round-table tbody');
                const colors = ['#dc3545', '#007bff', '#28a745', '#fd7e14', '#6610f2', '#17a2b8', '#e83e8c', '#20c997'];
                lineage.forEach((node, idx) => {
                    const durSec = node.start_time && node.end_time ? (new Date(node.end_time) - new Date(node.start_time)) / 1000 : null;
                    const durStr = durSec !== null ? `${Math.floor(durSec / 60)}分${Math.round(durSec % 60)}秒` : '-';
                    const perEpochStr = node.epochs && node.epochs.length > 0 && durSec !== null ? `${(durSec / node.epochs.length).toFixed(0)}秒/轮` : '-';
                    const lastMap = node.mAP50 && node.mAP50.length > 0 ? node.mAP50[node.mAP50.length - 1] : null;
                    const lastMap95 = node.mAP50_95 && node.mAP50_95.length > 0 ? node.mAP50_95[node.mAP50_95.length - 1] : null;
                    const dataHint = node.mAP50 && node.mAP50.length > 0
                        ? ''
                        : ` <span class="text-danger small" title="${node.metrics_error || '无曲线数据'}">(无曲线数据${node.metrics_error ? '：' + node.metrics_error : ''})</span>`;
                    const tr = document.createElement('tr');
                    tr.style.cursor = 'pointer';
                    tr.dataset.taskId = node.task_id;
                    tr.innerHTML = `
                        <td>第${node.iteration}轮</td>
                        <td>${node.name}${dataHint}</td>
                        <td><span class="badge ${this.getStatusBadgeClass(node.status)}">${this.getStatusText(node.status)}</span></td>
                        <td>${lastMap !== null ? lastMap.toFixed(4) : '-'}</td>
                        <td>${lastMap95 !== null ? lastMap95.toFixed(4) : '-'}</td>
                        <td>${durStr}</td>
                        <td>${perEpochStr}</td>`;
                    // 点击行 -> 单轮详情
                    tr.addEventListener('click', () => {
                        this._renderSingleRoundView(content, backBtn, title, node.task_id, renderOverview);
                    });
                    tbody.appendChild(tr);

                    // 3. 叠加 mAP 曲线数据
                    // （在 Chart 渲染时收集，见下方）
                });

                // 3. 绘制多代 mAP 叠加折线
                if (ChartLib) {
                    // 取所有有数据的节点，data 用 {x: epoch, y: value} 对象数组（不依赖 labels）
                    const mapNodes = lineage.filter(n => (n.mAP50 || []).length > 0 && (n.epochs || []).length === (n.mAP50 || []).length);
                    const mapCanvas = document.getElementById('overview-map-chart');
                    if (mapCanvas) {
                        const mapDatasets = mapNodes.map((n, idx) => ({
                            label: `第${n.iteration}轮 ${n.name}`,
                            data: n.mAP50.map((v, i) => ({ x: n.epochs[i], y: v })),
                            borderColor: colors[idx % colors.length],
                            fill: false,
                            tension: 0.1,
                            spanGaps: true
                        }));
                        if (mapDatasets.length === 0) {
                            // 兜底：无数据时显示提示而非空图
                            mapCanvas.parentElement.innerHTML = '<p class="text-muted">该任务无可用 mAP 曲线数据（无 results.csv 或数据为空）</p>';
                        } else {
                            new ChartLib(mapCanvas.getContext('2d'), {
                                type: 'line',
                                data: { datasets: mapDatasets },
                                options: {
                                    responsive: true,
                                    scales: {
                                        x: { type: 'linear', title: { display: true, text: 'epoch' } },
                                        y: { beginAtZero: true, title: { display: true, text: 'mAP' } }
                                    }
                                }
                            });
                        }
                    }
                    // 4. 绘制多代 Loss 叠加折线（box_loss 为代表）
                    const lossNodes = lineage.filter(n => (n.box_loss || []).length > 0 && (n.epochs || []).length === (n.box_loss || []).length);
                    const lossCanvas = document.getElementById('overview-loss-chart');
                    if (lossCanvas) {
                        const lossDatasets = lossNodes.map((n, idx) => ({
                            label: `第${n.iteration}轮 box_loss`,
                            data: n.box_loss.map((v, i) => ({ x: n.epochs[i], y: v })),
                            borderColor: colors[idx % colors.length],
                            fill: false,
                            tension: 0.1,
                            spanGaps: true
                        }));
                        if (lossDatasets.length === 0) {
                            lossCanvas.parentElement.innerHTML = '<p class="text-muted">该任务无可用 Loss 曲线数据（无 results.csv 或数据为空）</p>';
                        } else {
                            new ChartLib(lossCanvas.getContext('2d'), {
                                type: 'line',
                                data: { datasets: lossDatasets },
                                options: {
                                    responsive: true,
                                    scales: {
                                        x: { type: 'linear', title: { display: true, text: 'epoch' } },
                                        y: { title: { display: true, text: 'box_loss' } }
                                    }
                                }
                            });
                        }
                    }
                }
            } catch (error) {
                content.innerHTML = `<div class="alert alert-danger">加载对比数据异常: ${error.message}</div>`;
            }
        };

        await renderOverview();
    }

    // 单轮详情视图：内容区切换为该轮指标曲线（复用 _renderMetricsTab）+ 返回总览按钮
    _renderSingleRoundView(content, backBtn, title, roundTaskId, renderOverview) {
        backBtn.style.display = 'inline-block';
        title.textContent = '单轮训练指标';
        content.innerHTML = '<p class="text-muted">正在加载该轮指标...</p>';
        backBtn.onclick = () => renderOverview();
        this._renderMetricsTab(content, roundTaskId);
    }

    // 迭代训练弹窗：tab3 移出详情弹窗后，从列表按钮打开迭代表单
    showIterateModal(taskId) {
        const modal = this.createModal();
        const modalContent = document.createElement('div');
        modalContent.className = 'modal-content';
        modalContent.style.cssText = 'background-color:#fefefe;color:#1f2937;margin:5% auto;padding:20px;border:1px solid #888;width:60%;max-height:80%;overflow:auto;position:relative;';

        const title = document.createElement('h2');
        title.textContent = '迭代训练';
        modalContent.appendChild(title);

        const closeBtn = document.createElement('span');
        closeBtn.textContent = '\u00D7';
        closeBtn.style.cssText = 'color:#aaa;position:absolute;top:10px;right:15px;font-size:28px;font-weight:bold;cursor:pointer;line-height:1;';
        closeBtn.onclick = () => document.body.removeChild(modal);
        modalContent.appendChild(closeBtn);

        const container = document.createElement('div');
        container.style.marginTop = '15px';
        modalContent.appendChild(container);

        modal.appendChild(modalContent);
        document.body.appendChild(modal);
        modal.onclick = (event) => { if (event.target === modal) document.body.removeChild(modal); };

        this._renderIterateTab(container, taskId, modal);
    }

    // 创建模态框函数
    createModal() {
        const modal = document.createElement('div');
        modal.className = 'modal';
        modal.style.display = 'block';
        modal.style.position = 'fixed';
        modal.style.zIndex = '9999';
        modal.style.left = '0';
        modal.style.top = '0';
        modal.style.width = '100%';
        modal.style.height = '100%';
        modal.style.overflow = 'auto';
        modal.style.backgroundColor = 'rgba(0,0,0,0.4)';
        return modal;
    }

    // 显示模态框
    showModal(title, content, callback) {
        // 创建模态框
        const modal = this.createModal();

        // 创建模态框内容
        const modalContent = document.createElement('div');
        modalContent.className = 'modal-content';
        modalContent.style.backgroundColor = '#fefefe';
        modalContent.style.color = '#1f2937';
        modalContent.style.margin = '15% auto';
        modalContent.style.padding = '20px';
        modalContent.style.border = '1px solid #888';
        modalContent.style.width = '50%';
        modalContent.style.textAlign = 'center';

        // 添加标题
        const titleElement = document.createElement('h3');
        titleElement.textContent = title;
        modalContent.appendChild(titleElement);

        // 添加内容
        const contentElement = document.createElement('div');
        contentElement.innerHTML = content;
        modalContent.appendChild(contentElement);

        // 添加关闭按钮
        const closeButton = document.createElement('button');
        closeButton.textContent = '关闭';
        closeButton.className = 'btn btn-secondary mt-3';
        closeButton.onclick = function() {
            document.body.removeChild(modal);
        };
        modalContent.appendChild(closeButton);

        // 将模态框添加到文档中
        modal.appendChild(modalContent);
        document.body.appendChild(modal);

        // 点击模态框外部关闭
        window.onclick = (event) => {
            if (event.target === modal) {
                document.body.removeChild(modal);
            }
        };

        // 执行回调函数
        if (typeof callback === 'function') {
            callback();
        }

        return modal;
    }

    // 显示Toast提示
    showToast(message, type = 'info', duration = 3000) {
        const toast = document.createElement('div');
        toast.className = 'toast show';
        toast.style.position = 'fixed';
        toast.style.top = '20px';
        toast.style.right = '20px';
        toast.style.padding = '10px 20px';
        toast.style.borderRadius = '4px';
        toast.style.zIndex = '9999';
        toast.style.color = 'white';

        // 根据类型设置背景色
        switch (type) {
            case 'success':
                toast.style.backgroundColor = '#28a745';
                break;
            case 'error':
                toast.style.backgroundColor = '#dc3545';
                break;
            case 'warning':
                toast.style.backgroundColor = '#ffc107';
                toast.style.color = '#212529';
                break;
            case 'info':
            default:
                toast.style.backgroundColor = '#007bff';
                break;
        }

        toast.innerHTML = message;
        document.body.appendChild(toast);

        // 如果设置了持续时间，则自动关闭
        if (duration > 0) {
            setTimeout(() => {
                this.hideToast(toast);
            }, duration);
        }

        return toast;
    }

    // 隐藏Toast提示
    hideToast(toast) {
        if (document.body.contains(toast)) {
            document.body.removeChild(toast);
        }
    }
}

// 创建全局实例
window.trainingManager = new TrainingManager();

// 导出供其他模块使用
if (typeof module !== 'undefined' && module.exports) {
    module.exports = TrainingManager;
}