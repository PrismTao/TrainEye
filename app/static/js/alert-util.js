function showAlert(message, type, duration) {
    if (type === undefined) type = 'info';
    if (duration === undefined) duration = 4000;

    var container = document.getElementById('tabler-alert-container');
    if (!container) {
        container = document.createElement('div');
        container.id = 'tabler-alert-container';
        container.style.cssText = 'position: fixed; top: 20px; left: 50%; transform: translateX(-50%); z-index: 1080; max-width: 520px; min-width: 300px;';
        document.body.appendChild(container);
    }

    var icons = {
        success: 'bi-check-circle-fill',
        info: 'bi-info-circle-fill',
        warning: 'bi-exclamation-triangle-fill',
        danger: 'bi-x-circle-fill'
    };

    var alertEl = document.createElement('div');
    alertEl.className = 'alert alert-' + type + ' alert-dismissible fade show';
    alertEl.setAttribute('role', 'alert');
    alertEl.style.cssText = 'margin-bottom: 10px; box-shadow: 0 4px 12px rgba(0,0,0,0.15);';
    alertEl.innerHTML =
        '<div class="d-flex">' +
        '<div><i class="bi ' + (icons[type] || icons.info) + ' me-2"></i></div>' +
        '<div>' + message + '</div>' +
        '</div>' +
        '<a class="btn-close" data-bs-dismiss="alert" aria-label="close"></a>';

    container.appendChild(alertEl);

    if (duration > 0) {
        setTimeout(function() {
            if (alertEl.parentNode) {
                alertEl.classList.remove('show');
                setTimeout(function() {
                    if (alertEl.parentNode) {
                        alertEl.parentNode.removeChild(alertEl);
                    }
                }, 150);
            }
        }, duration);
    }

    return alertEl;
}

// 返回 Promise<boolean>，true=确认，false=取消
function showConfirm(message, title) {
    return new Promise(function(resolve) {
        var modalHtml =
            '<div class="modal fade" tabindex="-1" aria-hidden="true" data-bs-backdrop="static">' +
            '  <div class="modal-dialog modal-dialog-centered modal-auto-size">' +
            '    <div class="modal-content">' +
            '      <div class="modal-header">' +
            '        <h5 class="modal-title"><i class="bi bi-question-circle me-2"></i>' + (title || '确认操作') + '</h5>' +
            '        <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button>' +
            '      </div>' +
            '      <div class="modal-body" style="white-space: pre-wrap;">' + message + '</div>' +
            '      <div class="modal-footer">' +
            '        <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">取消</button>' +
            '        <button type="button" class="btn btn-primary" data-confirm-ok>确定</button>' +
            '      </div>' +
            '    </div>' +
            '  </div>' +
            '</div>';

        var modalEl = document.createElement('div');
        modalEl.innerHTML = modalHtml;
        var modalNode = modalEl.querySelector('.modal');
        document.body.appendChild(modalNode);

        // 叠加在已打开弹窗之上时手动抬层：Bootstrap 5 不自动堆叠 modal，
        // 同 z-index 会让本层 backdrop 压不住底层弹窗，看起来「没有遮罩」。
        // 每嵌套一层 +20（modal 1055 / backdrop 1050 为 Bootstrap 默认值）。
        var depth = document.querySelectorAll('.modal.show').length;
        if (depth > 0) {
            modalNode.style.zIndex = String(1055 + depth * 20);
        }

        var modal = new bootstrap.Modal(modalNode);
        var resolved = false;

        modalNode.querySelector('[data-confirm-ok]').addEventListener('click', function() {
            resolved = true;
            modal.hide();
        });

        // backdrop 由 Bootstrap 在 show 时插入 body 末尾，故在 shown 后再抬层
        modalNode.addEventListener('shown.bs.modal', function() {
            if (depth <= 0) return;
            var backdrops = document.querySelectorAll('.modal-backdrop');
            var myBackdrop = backdrops[backdrops.length - 1];
            if (myBackdrop) {
                myBackdrop.style.zIndex = String(1050 + depth * 20);
            }
        });

        modalNode.addEventListener('hidden.bs.modal', function() {
            if (modalNode.parentNode) {
                modalNode.parentNode.removeChild(modalNode);
            }
            // 底层弹窗仍开着时，Bootstrap 会误删 body 的 modal-open，
            // 导致底层弹窗滚动条与内边距错乱，需补回。
            if (document.querySelectorAll('.modal.show').length > 0) {
                document.body.classList.add('modal-open');
            }
            resolve(resolved);
        });

        modal.show();
    });
}
