/**
 * SPARKO-CV — Main JS Utilities
 * Toast notifications and shared utilities
 */

// ── Toast Notification ──
function showToast(message, type = 'info') {
    const container = document.getElementById('toastContainer');
    if (!container) return;

    const colors = {
        success: 'background:var(--success);',
        danger: 'background:var(--destructive);',
        warning: 'background:var(--warning);color:var(--warning-foreground);',
        info: 'background:var(--primary);',
    };

    const icons = {
        success: 'check-circle-2',
        danger: 'x-circle',
        warning: 'alert-triangle',
        info: 'info',
    };

    const toast = document.createElement('div');
    toast.className = 'toast';
    toast.style.cssText = colors[type] || colors.info;
    toast.innerHTML = `<i data-lucide="${icons[type] || icons.info}" style="width:1rem;height:1rem;flex-shrink:0;"></i> ${message}`;
    container.appendChild(toast);

    if (typeof lucide !== 'undefined') lucide.createIcons();

    setTimeout(() => {
        toast.style.opacity = '0';
        setTimeout(() => toast.remove(), 300);
    }, 3000);
}

// ── Close modals ONLY when clicking the backdrop overlay itself ──
// We listen on the backdrop elements, but only fire when e.target === the backdrop
// (not when clicking children like .modal-content)
document.addEventListener('click', function(e) {
    // e.target is the actual element clicked
    // Only close if it's the backdrop itself (the outer overlay div), not any child
    if (e.target.classList && e.target.classList.contains('modal-backdrop')) {
        e.target.classList.add('d-none');
    }
});
