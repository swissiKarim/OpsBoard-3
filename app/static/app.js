/* ============================================================
   OpsBoard – app.js
   Dark mode · Sidebar toggle · Toast · Modal
   No build step, no external resources — vanilla ES2020
   ============================================================ */

// ── Dark Mode ──────────────────────────────────────────────
const THEME_KEY = 'opsboard-theme';

function getPreferredTheme() {
  const stored = localStorage.getItem(THEME_KEY);
  if (stored === 'dark' || stored === 'light') return stored;
  return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
}

function applyTheme(theme) {
  document.documentElement.setAttribute('data-theme', theme);
  localStorage.setItem(THEME_KEY, theme);
}

function toggleTheme() {
  const current = document.documentElement.getAttribute('data-theme') || getPreferredTheme();
  applyTheme(current === 'dark' ? 'light' : 'dark');
}

// Apply theme immediately (before DOMContentLoaded) to avoid flash
applyTheme(getPreferredTheme());

// ── Sidebar Toggle (mobile) ────────────────────────────────
function initSidebar() {
  const sidebar  = document.getElementById('sidebar');
  const overlay  = document.getElementById('sidebar-overlay');
  const toggleBtn = document.getElementById('sidebar-toggle');

  if (!sidebar) return;

  function openSidebar() {
    sidebar.classList.add('open');
    if (overlay) overlay.classList.add('open');
    document.body.style.overflow = 'hidden';
    toggleBtn && toggleBtn.setAttribute('aria-expanded', 'true');
  }

  function closeSidebar() {
    sidebar.classList.remove('open');
    if (overlay) overlay.classList.remove('open');
    document.body.style.overflow = '';
    toggleBtn && toggleBtn.setAttribute('aria-expanded', 'false');
  }

  toggleBtn && toggleBtn.addEventListener('click', () => {
    sidebar.classList.contains('open') ? closeSidebar() : openSidebar();
  });

  overlay && overlay.addEventListener('click', closeSidebar);

  // Close on Escape
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && sidebar.classList.contains('open')) {
      closeSidebar();
    }
  });

  // Close sidebar when navigating on mobile
  sidebar.querySelectorAll('.sidebar-link').forEach(link => {
    link.addEventListener('click', () => {
      if (window.innerWidth < 1024) closeSidebar();
    });
  });
}

// ── Theme toggle button ────────────────────────────────────
function initThemeToggle() {
  const btn = document.querySelector('[data-testid="theme-toggle"]');
  if (!btn) return;
  btn.addEventListener('click', toggleTheme);
}

// ── Toast notifications ────────────────────────────────────
function showToast(message, type = 'success', duration = 4000) {
  let container = document.querySelector('.toast-container');
  if (!container) {
    container = document.createElement('div');
    container.className = 'toast-container';
    container.setAttribute('aria-live', 'polite');
    container.setAttribute('aria-atomic', 'false');
    document.body.appendChild(container);
  }

  const toast = document.createElement('div');
  toast.className = `toast toast-${type}`;
  toast.setAttribute('role', 'status');
  toast.setAttribute('data-testid', 'toast');
  toast.textContent = message;
  container.appendChild(toast);

  setTimeout(() => {
    toast.style.opacity = '0';
    toast.style.transition = 'opacity 0.3s ease';
    setTimeout(() => toast.remove(), 300);
  }, duration);
}

// Expose globally
window.showToast = showToast;

// ── Modal helpers ──────────────────────────────────────────
function initModals() {
  document.querySelectorAll('[data-modal-open]').forEach(btn => {
    btn.addEventListener('click', () => {
      const id = btn.getAttribute('data-modal-open');
      openModal(id);
    });
  });

  document.querySelectorAll('[data-modal-close]').forEach(btn => {
    btn.addEventListener('click', () => {
      const id = btn.getAttribute('data-modal-close') ||
                 btn.closest('.modal-backdrop')?.id;
      if (id) closeModal(id);
    });
  });

  document.querySelectorAll('.modal-backdrop').forEach(backdrop => {
    backdrop.addEventListener('click', (e) => {
      if (e.target === backdrop) closeModal(backdrop.id);
    });
  });

  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
      const open = document.querySelector('.modal-backdrop.open');
      if (open) closeModal(open.id);
    }
  });
}

function openModal(id) {
  const modal = document.getElementById(id);
  if (!modal) return;
  modal.classList.add('open');
  document.body.style.overflow = 'hidden';
  // Focus first focusable element
  const focusable = modal.querySelector(
    'button, input, select, textarea, [href], [tabindex]:not([tabindex="-1"])'
  );
  focusable && focusable.focus();
  // Trap focus inside modal
  trapFocus(modal);
}

function closeModal(id) {
  const modal = document.getElementById(id);
  if (!modal) return;
  modal.classList.remove('open');
  document.body.style.overflow = '';
}

window.openModal  = openModal;
window.closeModal = closeModal;

function trapFocus(modal) {
  const focusables = modal.querySelectorAll(
    'button:not([disabled]), input:not([disabled]), select:not([disabled]),' +
    'textarea:not([disabled]), [href], [tabindex]:not([tabindex="-1"])'
  );
  if (!focusables.length) return;
  const first = focusables[0];
  const last  = focusables[focusables.length - 1];

  function handler(e) {
    if (e.key !== 'Tab') return;
    if (e.shiftKey) {
      if (document.activeElement === first) { e.preventDefault(); last.focus(); }
    } else {
      if (document.activeElement === last) { e.preventDefault(); first.focus(); }
    }
    // Remove handler when modal closes
    if (!modal.classList.contains('open')) {
      modal.removeEventListener('keydown', handler);
    }
  }
  modal.addEventListener('keydown', handler);
}

// ── Search: sync input → URL param ────────────────────────
function initSearchInput() {
  const input = document.querySelector('[data-testid="search-input"]');
  if (!input) return;

  const params = new URLSearchParams(window.location.search);
  const q = params.get('q') || '';
  if (q) input.value = q;

  let debounceTimer;
  input.addEventListener('input', () => {
    clearTimeout(debounceTimer);
    debounceTimer = setTimeout(() => {
      const url = new URL(window.location.href);
      const val = input.value.trim();
      if (val) {
        url.searchParams.set('q', val);
      } else {
        url.searchParams.delete('q');
      }
      window.history.replaceState({}, '', url.toString());
    }, 300);
  });
}

// ── Initialise on DOM ready ────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  initThemeToggle();
  initSidebar();
  initModals();
  initSearchInput();
});
