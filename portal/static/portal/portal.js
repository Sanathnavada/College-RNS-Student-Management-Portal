(() => {
  'use strict';
  const menu = document.querySelector('.menu-toggle');
  const sidebar = document.querySelector('.campus-sidebar');
  const mobileLayout = matchMedia('(max-width: 800px)');
  const syncSidebar = () => { if (sidebar) sidebar.inert = mobileLayout.matches && !document.body.classList.contains('sidebar-open'); };
  syncSidebar();
  mobileLayout.addEventListener('change', syncSidebar);
  const closeMenu = () => { document.body.classList.remove('sidebar-open'); if (menu) { menu.setAttribute('aria-expanded', 'false'); menu.setAttribute('aria-label', 'Open navigation'); } syncSidebar(); };
  if (menu) {
    menu.addEventListener('click', () => {
      const open = document.body.classList.toggle('sidebar-open');
      menu.setAttribute('aria-expanded', String(open));
      menu.setAttribute('aria-label', open ? 'Close navigation' : 'Open navigation');
      syncSidebar();
      if (open) document.querySelector('.campus-nav-link')?.focus();
    });
    document.querySelector('.sidebar-scrim')?.addEventListener('click', closeMenu);
    document.addEventListener('keydown', event => { if (event.key === 'Escape' && document.body.classList.contains('sidebar-open')) { closeMenu(); menu.focus(); } });
  }
  const title = document.querySelector('.content-header h1');
  if (title) document.title = title.textContent.trim() + ' | RNSIT';
  const toggle = document.querySelector('.password-toggle');
  if (toggle) toggle.addEventListener('click', () => {
    const password = document.getElementById('password');
    const show = password.type === 'password';
    password.type = show ? 'text' : 'password';
    toggle.textContent = show ? 'Hide password' : 'Show password';
    toggle.setAttribute('aria-pressed', String(show));
  });


  document.querySelectorAll('.content-wrapper form').forEach(form => {
    const card = form.closest('.card');
    if (!card || !form.querySelector('.form-control')) return;
    card.classList.add('compact-form-card');
    const fieldCount = form.querySelectorAll('.form-control').length;
    if (fieldCount <= 2) card.classList.add('short-form-card');
    if (fieldCount === 1) card.classList.add('single-control-form');
    if (form.classList.contains('structured-form')) return;
    const body = form.querySelector('.card-body') || form.closest('.card-body');
    if (!body || body.classList.contains('import-body')) return;
    body.classList.add('compact-grid');
    body.querySelectorAll(':scope > .form-group').forEach(group => {
      if (!group.querySelector('.form-control')) group.classList.add('form-notices');
    });
  });

  const methods = document.querySelector('.form-methods');
  if (methods) {
    const tabs = Array.from(methods.querySelectorAll('[role=tab]'));
    const storageKey = 'entry-method:' + location.pathname;
    const selectTab = tab => {
      tabs.forEach(item => {
        const selected = item === tab;
        item.setAttribute('aria-selected', String(selected));
        item.tabIndex = selected ? 0 : -1;
        document.getElementById(item.getAttribute('aria-controls')).hidden = !selected;
      });
      try { sessionStorage.setItem(storageKey, tab.id); } catch (_) { /* Optional preference storage. */ }
    };
    let saved;
    try { saved = sessionStorage.getItem(storageKey); } catch (_) { /* Use manual entry. */ }
    selectTab(tabs.find(tab => tab.id === saved) || tabs[0]);
    methods.classList.add('is-ready');
    tabs.forEach((tab, index) => {
      tab.addEventListener('click', () => selectTab(tab));
      tab.addEventListener('keydown', event => {
        let next;
        if (event.key === 'ArrowRight') next = tabs[(index + 1) % tabs.length];
        if (event.key === 'ArrowLeft') next = tabs[(index + tabs.length - 1) % tabs.length];
        if (event.key === 'Home') next = tabs[0];
        if (event.key === 'End') next = tabs[tabs.length - 1];
        if (next) { event.preventDefault(); selectTab(next); next.focus(); }
      });
    });
  }

  document.querySelectorAll('.campus-app table').forEach(table => {
    const wrapper = document.createElement('div');
    wrapper.className = 'table-scroll';
    wrapper.tabIndex = 0;
    wrapper.setAttribute('role', 'region');
    wrapper.setAttribute('aria-label', 'Scrollable records');
    table.before(wrapper); wrapper.append(table);
    const hasData = Array.from(table.rows).some(row => row.querySelector('td'));
    if (!hasData) {
      const row = table.insertRow(); const cell = row.insertCell();
      cell.colSpan = Math.max(1, table.querySelectorAll('tr:first-child th').length);
      cell.className = 'empty-cell';
      cell.innerHTML = '<span class="empty-icon" aria-hidden="true">â—‡</span><strong class="empty-title">Nothing here yet</strong><span>Records will appear here when they are added or match your selection.</span>';
    }
    if (matchMedia('(max-width: 800px)').matches && table.scrollWidth > wrapper.clientWidth) {
      const hint = document.createElement('p'); hint.className = 'table-hint'; hint.textContent = 'Swipe horizontally to see all columns â†’'; wrapper.after(hint);
    }
  });
  document.querySelectorAll('.campus-app .form-group').forEach((group, index) => {
    const field = group.querySelector('input:not([type=hidden]), select, textarea');
    const label = group.querySelector('label');
    if (field && label && !label.htmlFor) { if (!field.id) field.id = 'campus-field-' + index; label.htmlFor = field.id; }
  });
  document.querySelectorAll('form').forEach(form => {
    const action = new URL(form.action, location.href).pathname;
    if (form.hasAttribute('data-confirm-delete') || /^\/delete_(course|staff|student|subject|session|admin)$/.test(action)) {
      const button = form.querySelector('[type=submit]');
      if (button) { button.textContent = 'Delete record'; button.classList.remove('btn-primary'); button.classList.add('btn-danger'); }
      form.addEventListener('submit', event => { if (!window.confirm('Delete this record? Related records may also be removed. This action cannot be undone.')) event.preventDefault(); });
    }
  });
})();
