window.StatusUtils = {
    getStatusText: function(status) {
        var statusMap = {
            processing: '处理中',
            available: '可用',
            error: '错误',
            pending: '未训练',
            running: '运行中',
            training: '训练中',
            completed: '已完成',
            failed: '失败',
            cancelled: '已取消',
            active: '进行中',
            inactive: '已完成',
            downloading_model: '下载模型中'
        };
        return statusMap[status] || status;
    },

    getStatusBadgeClass: function(status, variant) {
        if (variant === 'light') {
            var lightStatusMap = {
                processing: 'bg-yellow-lt text-yellow',
                pending: 'bg-yellow-lt text-yellow',
                available: 'bg-green-lt text-green',
                completed: 'bg-green-lt text-green',
                inactive: 'bg-green-lt text-green',
                error: 'bg-red-lt text-red',
                failed: 'bg-red-lt text-red',
                running: 'bg-blue-lt text-blue',
                training: 'bg-blue-lt text-blue',
                active: 'bg-blue-lt text-blue',
                cancelled: 'bg-secondary-lt text-secondary'
            };
            return lightStatusMap[status] || 'bg-secondary-lt text-secondary';
        }

        var solidStatusMap = {
            processing: 'bg-warning',
            pending: 'bg-warning',
            available: 'bg-success',
            completed: 'bg-success',
            inactive: 'bg-success',
            error: 'bg-danger',
            failed: 'bg-danger',
            running: 'bg-primary',
            training: 'bg-primary',
            active: 'bg-primary',
            downloading_model: 'bg-primary',
            cancelled: 'bg-secondary'
        };
        return solidStatusMap[status] || 'bg-secondary';
    },

    getTaskTypeText: function(taskType) {
        var taskTypeMap = {
            detection: '目标检测',
            segmentation: '实例分割',
            pose: '关键点/姿态估计',
            obb: '旋转框检测',
            detect: '目标检测',
            segment: '实例分割',
            keypoints: '关键点/姿态估计'
        };
        return taskTypeMap[taskType] || taskType || '目标检测';
    }
};
