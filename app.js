document.addEventListener('DOMContentLoaded', () => {
  // Mobile sidebar drawer toggle
  const sidebar = document.getElementById('appSidebar');
  const toggleButtons = document.querySelectorAll('[data-toggle-sidebar]');
  toggleButtons.forEach((btn) => {
    btn.addEventListener('click', () => {
      if (sidebar) sidebar.classList.toggle('open');
    });
  });

  // Tab switcher
  document.querySelectorAll('[data-tab-group]').forEach((group) => {
    const groupName = group.getAttribute('data-tab-group');
    const buttons = group.querySelectorAll('[data-tab-target]');
    buttons.forEach((btn) => {
      btn.addEventListener('click', () => {
        const targetId = btn.getAttribute('data-tab-target');
        buttons.forEach((b) => b.classList.remove('active'));
        btn.classList.add('active');
        document
          .querySelectorAll(`[data-tab-panel="${groupName}"]`)
          .forEach((panel) => {
            panel.hidden = panel.id !== targetId;
          });
      });
    });
  });

  // Modal open / close triggers
  document.querySelectorAll('[data-open-modal]').forEach((trigger) => {
    trigger.addEventListener('click', () => {
      const id = trigger.getAttribute('data-open-modal');
      const modal = id ? document.getElementById(id) : null;
      if (modal) modal.classList.add('open');
    });
  });

  document.querySelectorAll('[data-close-modal]').forEach((closer) => {
    closer.addEventListener('click', () => {
      const backdrop = closer.closest('.modal-backdrop');
      if (backdrop) backdrop.classList.remove('open');
    });
  });

  document.querySelectorAll('.modal-backdrop').forEach((backdrop) => {
    backdrop.addEventListener('click', (e) => {
      if (e.target === backdrop) backdrop.classList.remove('open');
    });
  });

  // Live table search filter
  document.querySelectorAll('[data-table-search]').forEach((input) => {
    input.addEventListener('input', () => {
      const tableId = input.getAttribute('data-table-search');
      const query = input.value.trim().toLowerCase();
      const rows = document.querySelectorAll(`#${tableId} tbody tr`);
      rows.forEach((row) => {
        const text = row.textContent?.toLowerCase() || '';
        row.style.display = text.includes(query) ? '' : 'none';
      });
    });
  });

  // Check backend server availability (optional live indicator on static HTML pages)
  const statusEl = document.getElementById('serverStatusText');
  if (statusEl) {
    fetch('/api/auth/status')
      .then((r) => (r.ok ? r.json() : null))
      .then((data) => {
        if (data && data.schoolName) {
          statusEl.textContent = `${data.schoolName} Server Online`;
        }
      })
      .catch(() => {
        statusEl.textContent = 'Offline HTML Preview Mode';
      });
  }
});
