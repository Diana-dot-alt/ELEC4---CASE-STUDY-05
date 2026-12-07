(() => {
  const loginForm = document.querySelector('#login-form');
  const password = document.querySelector('#password');
  const passwordToggle = document.querySelector('[data-password-toggle]');

  if (password && passwordToggle) {
    passwordToggle.addEventListener('click', () => {
      const showing = password.type === 'password';
      password.type = showing ? 'text' : 'password';
      passwordToggle.setAttribute('aria-pressed', String(showing));
      passwordToggle.setAttribute('aria-label', showing ? 'Hide password' : 'Show password');
    });
  }

  if (loginForm) {
    loginForm.addEventListener('submit', (event) => {
      event.preventDefault();
      if (!loginForm.reportValidity()) return;
      window.location.href = 'dashboard.html';
    });
  }

  const appShell = document.querySelector('#app-shell');
  const sidebar = document.querySelector('#sidebar');
  const sidebarToggles = document.querySelectorAll('[data-sidebar-toggle]');

  const setSidebarOpen = (open) => {
    if (!appShell) return;
    appShell.classList.toggle('sidebar-open', open);
    document.querySelectorAll('[data-sidebar-toggle][aria-controls]').forEach((button) => {
      button.setAttribute('aria-expanded', String(open));
      button.setAttribute('aria-label', open ? 'Close navigation' : 'Open navigation');
    });
  };

  sidebarToggles.forEach((button) => {
    button.addEventListener('click', () => {
      setSidebarOpen(!appShell?.classList.contains('sidebar-open'));
    });
  });

  if (sidebar) {
    sidebar.querySelectorAll('a').forEach((link) => {
      link.addEventListener('click', () => {
        if (window.matchMedia('(max-width: 640px)').matches) setSidebarOpen(false);
      });
    });
  }

  document.querySelectorAll('[data-dropdown-toggle]').forEach((button) => {
    const menu = document.getElementById(button.dataset.dropdownToggle);
    if (!menu) return;

    button.addEventListener('click', (event) => {
      event.stopPropagation();
      const willOpen = menu.hidden;
      closeDropdowns();
      menu.hidden = !willOpen;
      button.setAttribute('aria-expanded', String(willOpen));
    });

    menu.addEventListener('click', (event) => event.stopPropagation());
  });

  function closeDropdowns() {
    document.querySelectorAll('[data-dropdown-toggle]').forEach((button) => {
      button.setAttribute('aria-expanded', 'false');
      const menu = document.getElementById(button.dataset.dropdownToggle);
      if (menu) menu.hidden = true;
    });
  }

  document.addEventListener('click', closeDropdowns);
  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape') {
      closeDropdowns();
      setSidebarOpen(false);
    }
  });

  document.querySelectorAll('[data-demo-nav]').forEach((control) => {
    control.addEventListener('click', (event) => {
      event.preventDefault();
      showToast(`${control.dataset.demoNav} is a preview-only item. More features are planned for a later phase.`);
      closeDropdowns();
      setSidebarOpen(false);
    });
  });

  document.querySelectorAll('[data-goto]').forEach((control) => {
    control.addEventListener('click', () => {
      window.location.href = control.dataset.goto;
    });
  });

  document.querySelectorAll('[data-dismiss-banner]').forEach((button) => {
    button.addEventListener('click', () => button.closest('.demo-banner')?.remove());
  });

  initializeEmployeeManagement();
  initializeRateConfiguration();
  initializeTimeRecords();
  initializePayrollComputation();
  initializePayrollReview();
  initializePayrollRecords();
  initializeReportsWorkspace();
  initializeEmployeePortal();

  const dateDisplay = document.querySelector('#today-date');
  if (dateDisplay) {
    dateDisplay.textContent = new Intl.DateTimeFormat('en-PH', {
      weekday: 'short',
      month: 'short',
      day: 'numeric',
      year: 'numeric',
    }).format(new Date());
  }

  function initializeEmployeeManagement() {
    const tableBody = document.querySelector('#employee-table-body');
    const dialog = document.querySelector('#employee-dialog');
    const form = document.querySelector('#employee-form');
    if (!tableBody || !dialog || !form) return;

    let employees = [
      { id: 1, number: 'PSU-PT-001', name: 'Alyssa Mendoza', email: 'alyssa.mendoza@example.test', department: 'Library Services', role: 'Library Assistant', rate: 110, status: 'Active' },
      { id: 2, number: 'PSU-PT-002', name: 'Benjamin Cruz', email: 'benjamin.cruz@example.test', department: 'Information Technology', role: 'IT Support Aide', rate: 125, status: 'Active' },
      { id: 3, number: 'PSU-PT-003', name: 'Camille Reyes', email: 'camille.reyes@example.test', department: 'Student Affairs', role: 'Office Assistant', rate: 105, status: 'Active' },
      { id: 4, number: 'PSU-PT-004', name: 'Daniel Flores', email: 'daniel.flores@example.test', department: 'Finance Office', role: 'Records Encoder', rate: 115, status: 'Active' },
      { id: 5, number: 'PSU-PT-005', name: 'Elena Bautista', email: 'elena.bautista@example.test', department: 'Records Office', role: 'Document Clerk', rate: 100, status: 'Inactive' },
      { id: 6, number: 'PSU-PT-006', name: 'Francis Villanueva', email: 'francis.villanueva@example.test', department: 'Library Services', role: 'Circulation Aide', rate: 110, status: 'Active' },
    ];
    let nextId = 7;

    const searchInput = document.querySelector('#employee-search');
    const departmentFilter = document.querySelector('#department-filter');
    const statusFilter = document.querySelector('#status-filter');
    const emptyState = document.querySelector('#employee-empty-state');
    const errorMessage = document.querySelector('#employee-form-error');
    const moneyFormat = new Intl.NumberFormat('en-PH', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    const formFields = {
      id: document.querySelector('#employee-record-id'),
      number: document.querySelector('#employee-number'),
      name: document.querySelector('#employee-full-name'),
      email: document.querySelector('#employee-email'),
      department: document.querySelector('#employee-department'),
      role: document.querySelector('#employee-role'),
      rate: document.querySelector('#employee-hourly-rate'),
      status: document.querySelector('#employee-status'),
    };

    const escapeHtml = (value) => String(value).replace(/[&<>"']/g, (character) => ({
      '&': '&amp;',
      '<': '&lt;',
      '>': '&gt;',
      '"': '&quot;',
      "'": '&#39;',
    })[character]);

    const filteredEmployees = () => {
      const query = searchInput.value.trim().toLocaleLowerCase();
      const department = departmentFilter.value;
      const status = statusFilter.value;
      return employees.filter((employee) => {
        const matchesQuery = !query || [employee.name, employee.number, employee.email, employee.department, employee.role]
          .some((value) => value.toLocaleLowerCase().includes(query));
        return matchesQuery &&
          (!department || employee.department === department) &&
          (!status || employee.status === status);
      });
    };

    const renderEmployees = () => {
      const shown = filteredEmployees();
      const activeCount = employees.filter((employee) => employee.status === 'Active').length;
      const inactiveCount = employees.length - activeCount;

      document.querySelector('#employee-total').textContent = String(employees.length);
      document.querySelector('#employee-total-footer').textContent = String(employees.length);
      document.querySelector('#employee-active').textContent = String(activeCount);
      document.querySelector('#employee-inactive').textContent = String(inactiveCount);
      document.querySelector('#employee-visible-count').textContent = String(shown.length);
      document.querySelector('#sidebar-employee-count').textContent = String(employees.length);
      document.querySelector('#employee-range').textContent = shown.length ? `1–${shown.length}` : '0';
      emptyState.hidden = shown.length > 0;
      tableBody.closest('.employee-table-wrap').classList.toggle('has-no-results', shown.length === 0);

      tableBody.innerHTML = shown.map((employee) => {
        const initials = employee.name.split(/\s+/).slice(0, 2).map((part) => part.charAt(0)).join('').toLocaleUpperCase();
        const safeId = escapeHtml(employee.id);
        const safeName = escapeHtml(employee.name);
        const safeEmail = escapeHtml(employee.email);
        const safeNumber = escapeHtml(employee.number);
        const safeDepartment = escapeHtml(employee.department);
        const safeRole = escapeHtml(employee.role);
        const safeStatus = escapeHtml(employee.status);
        const statusClass = employee.status === 'Active' ? 'employee-status-active' : 'employee-status-inactive';
        const actionLabel = employee.status === 'Active' ? 'Deactivate' : 'Activate';
        return `<tr>
          <td><span class="employee-person-avatar">${escapeHtml(initials)}</span><span class="employee-person-copy"><strong>${safeName}</strong><small>${safeEmail}</small></span></td>
          <td><span class="employee-number">${safeNumber}</span></td>
          <td><span class="employee-department">${safeDepartment}</span><small class="employee-role">${safeRole}</small></td>
          <td class="employee-rate">₱${moneyFormat.format(employee.rate)}</td>
          <td><span class="employee-status ${statusClass}"><span></span>${safeStatus}</span></td>
          <td><div class="employee-row-actions">
            <button type="button" class="employee-edit-button" data-edit-employee="${safeId}" aria-label="Edit ${safeName}">Edit</button>
            <button type="button" class="employee-status-button" data-toggle-employee="${safeId}" aria-label="${actionLabel} ${safeName}">${actionLabel}</button>
          </div></td>
        </tr>`;
      }).join('');
    };

    const closeDialog = () => {
      if (dialog.open) dialog.close();
      form.reset();
      formFields.id.value = '';
      errorMessage.hidden = true;
      errorMessage.textContent = '';
    };

    const openDialog = (employee) => {
      form.reset();
      errorMessage.hidden = true;
      errorMessage.textContent = '';
      formFields.id.value = employee ? String(employee.id) : '';
      document.querySelector('#employee-dialog-title').textContent = employee ? 'Edit employee' : 'Add employee';
      document.querySelector('#employee-save-button').textContent = employee ? 'Save changes' : 'Save employee';
      if (employee) {
        formFields.number.value = employee.number;
        formFields.name.value = employee.name;
        formFields.email.value = employee.email;
        formFields.department.value = employee.department;
        formFields.role.value = employee.role;
        formFields.rate.value = employee.rate.toFixed(2);
        formFields.status.value = employee.status;
      }
      dialog.showModal();
      formFields.number.focus();
    };

    document.querySelector('[data-open-employee-dialog]').addEventListener('click', () => openDialog(null));
    document.querySelectorAll('[data-close-employee-dialog]').forEach((button) => button.addEventListener('click', closeDialog));

    dialog.addEventListener('click', (event) => {
      if (event.target === dialog) closeDialog();
    });

    form.addEventListener('input', () => {
      errorMessage.hidden = true;
      errorMessage.textContent = '';
    });

    form.addEventListener('submit', (event) => {
      event.preventDefault();
      if (!form.reportValidity()) return;

      const editingId = Number(formFields.id.value) || null;
      const number = formFields.number.value.trim();
      const name = formFields.name.value.trim();
      const email = formFields.email.value.trim();
      const rate = Number(formFields.rate.value);
      const duplicate = employees.find((employee) =>
        employee.id !== editingId &&
        (employee.number.toLocaleLowerCase() === number.toLocaleLowerCase() ||
          employee.email.toLocaleLowerCase() === email.toLocaleLowerCase())
      );

      if (duplicate) {
        errorMessage.textContent = duplicate.number.toLocaleLowerCase() === number.toLocaleLowerCase()
          ? 'That employee number is already in use in this demo.'
          : 'That email address is already in use in this demo.';
        errorMessage.hidden = false;
        return;
      }

      if (!Number.isFinite(rate) || rate <= 0) {
        errorMessage.textContent = 'Enter a valid hourly rate greater than zero.';
        errorMessage.hidden = false;
        return;
      }

      const record = {
        id: editingId || nextId++,
        number,
        name,
        email,
        department: formFields.department.value,
        role: formFields.role.value.trim(),
        rate,
        status: formFields.status.value,
      };

      if (editingId) {
        employees = employees.map((employee) => employee.id === editingId ? record : employee);
      } else {
        employees = [record, ...employees];
      }

      renderEmployees();
      closeDialog();
      showToast(editingId ? 'Employee profile updated in this demo.' : 'Employee added to this demo.');
    });

    tableBody.addEventListener('click', (event) => {
      const editButton = event.target.closest('[data-edit-employee]');
      if (editButton) {
        const employee = employees.find((item) => item.id === Number(editButton.dataset.editEmployee));
        if (employee) openDialog(employee);
        return;
      }

      const statusButton = event.target.closest('[data-toggle-employee]');
      if (!statusButton) return;
      const employee = employees.find((item) => item.id === Number(statusButton.dataset.toggleEmployee));
      if (!employee) return;

      const newStatus = employee.status === 'Active' ? 'Inactive' : 'Active';
      const confirmation = newStatus === 'Inactive'
        ? `Deactivate ${employee.name} in this demo?`
        : `Reactivate ${employee.name} in this demo?`;
      if (!window.confirm(confirmation)) return;

      employee.status = newStatus;
      renderEmployees();
      showToast(`${employee.name} marked ${newStatus.toLocaleLowerCase()} in this demo.`);
    });

    [searchInput, departmentFilter, statusFilter].forEach((control) => {
      control.addEventListener('input', renderEmployees);
      control.addEventListener('change', renderEmployees);
    });

    document.querySelector('[data-clear-employee-filters]').addEventListener('click', () => {
      searchInput.value = '';
      departmentFilter.value = '';
      statusFilter.value = '';
      renderEmployees();
      searchInput.focus();
    });

    document.querySelector('[data-export-employees]').addEventListener('click', () => {
      const csvCell = (value) => `"${String(value).replace(/"/g, '""')}"`;
      const columns = ['Employee number', 'Full name', 'Email', 'Department', 'Position', 'Hourly rate (PHP)', 'Status'];
      const rows = filteredEmployees().map((employee) => [
        employee.number, employee.name, employee.email, employee.department, employee.role, employee.rate.toFixed(2), employee.status,
      ]);
      const content = [columns, ...rows].map((row) => row.map(csvCell).join(',')).join('\r\n');
      const blobUrl = URL.createObjectURL(new Blob([`\uFEFF${content}`], { type: 'text/csv;charset=utf-8' }));
      const download = document.createElement('a');
      download.href = blobUrl;
      download.download = 'psu-demo-employees.csv';
      document.body.append(download);
      download.click();
      download.remove();
      window.setTimeout(() => URL.revokeObjectURL(blobUrl), 1000);
      showToast(`Exported ${rows.length} visible sample profile${rows.length === 1 ? '' : 's'} as CSV.`);
    });

    const params = new URLSearchParams(window.location.search);
    renderEmployees();
    if (params.get('action') === 'add') openDialog(null);
  }

  function initializeRateConfiguration() {
    const tableBody = document.querySelector('#rate-set-table-body');
    const dialog = document.querySelector('#rate-dialog');
    const form = document.querySelector('#rate-form');
    if (!tableBody || !dialog || !form) return;

    const deductionTypes = [
      { key: 'sss', label: 'SSS contribution' },
      { key: 'philhealth', label: 'PhilHealth contribution' },
      { key: 'pagibig', label: 'Pag-IBIG contribution' },
      { key: 'tax', label: 'Withholding tax' },
    ];

    const makeRule = (method, value, threshold, cap) => ({ method, value, threshold, cap });
    const makeSet = (id, name, effectiveFrom, effectiveTo, status, deductions, multiplier) => ({
      id,
      name,
      effectiveFrom,
      effectiveTo,
      status,
      deductions,
      overtime: {
        multiplier,
        eligibility: 'Illustrative eligible overtime only. Confirm approved rules with the office before real use.',
      },
    });

    let rateSets = [
      makeSet(1, '2025 Demo Rate Set', '2025-01-01', '2025-12-31', 'Archived', {
        sss: makeRule('percent', 4, 0, 850),
        philhealth: makeRule('percent', 1.8, 0, 900),
        pagibig: makeRule('fixed', 90, 0, 90),
        tax: makeRule('percent', 0, 18000, 800),
      }, 1.2),
      makeSet(2, '2026 Illustrative Set', '2026-01-01', '2026-12-31', 'Active', {
        sss: makeRule('percent', 4.5, 0, 900),
        philhealth: makeRule('percent', 2, 0, 1000),
        pagibig: makeRule('fixed', 100, 0, 100),
        tax: makeRule('percent', 1.5, 20000, 1000),
      }, 1.25),
      makeSet(3, '2027 Draft Rules', '2027-01-01', '2027-12-31', 'Scheduled', {
        sss: makeRule('percent', 5, 0, 950),
        philhealth: makeRule('percent', 2.2, 0, 1050),
        pagibig: makeRule('fixed', 100, 0, 100),
        tax: makeRule('percent', 1.5, 22000, 1100),
      }, 1.3),
    ];
    let nextId = 4;
    let selectedSetId = 2;

    const errorMessage = document.querySelector('#rate-form-error');
    const fields = {
      id: document.querySelector('#rate-record-id'),
      name: document.querySelector('#rate-set-name'),
      from: document.querySelector('#rate-effective-from'),
      to: document.querySelector('#rate-effective-to'),
      status: document.querySelector('#rate-set-status'),
      multiplier: document.querySelector('#rate-overtime-multiplier'),
    };
    const moneyFormat = new Intl.NumberFormat('en-PH', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    const escapeHtml = (value) => String(value).replace(/[&<>"']/g, (character) => ({
      '&': '&amp;',
      '<': '&lt;',
      '>': '&gt;',
      '"': '&quot;',
      "'": '&#39;',
    })[character]);

    const todayIso = () => {
      const now = new Date();
      const localDate = new Date(now.getTime() - now.getTimezoneOffset() * 60000);
      return localDate.toISOString().slice(0, 10);
    };

    const formatDate = (dateValue) => {
      if (!dateValue) return 'Open-ended';
      const parsed = new Date(`${dateValue}T12:00:00`);
      return new Intl.DateTimeFormat('en-PH', { month: 'short', day: 'numeric', year: 'numeric' }).format(parsed);
    };

    const getStatusClass = (status) => `rate-status-${status.toLocaleLowerCase()}`;

    const formatRuleValue = (rule) => rule.method === 'percent'
      ? `${moneyFormat.format(rule.value)}%`
      : `₱${moneyFormat.format(rule.value)}`;

    const renderRateDetails = () => {
      const selected = rateSets.find((rateSet) => rateSet.id === selectedSetId);
      const grid = document.querySelector('#rate-rule-grid');
      const statusBadge = document.querySelector('#rate-detail-status');
      const title = document.querySelector('#rate-details-title');
      const subtitle = document.querySelector('#rate-details-subtitle');
      const overtime = document.querySelector('#overtime-detail');

      if (!selected) {
        title.textContent = 'Illustrative rate details';
        subtitle.textContent = 'Select a rate set above to inspect its demo rules.';
        statusBadge.hidden = true;
        grid.innerHTML = '';
        overtime.innerHTML = '';
        return;
      }

      statusBadge.hidden = false;
      title.textContent = selected.name;
      subtitle.textContent = `Effective ${formatDate(selected.effectiveFrom)} – ${formatDate(selected.effectiveTo)}. All rules shown are fictional examples.`;
      statusBadge.className = `status-badge rate-detail-status ${getStatusClass(selected.status)}`;
      statusBadge.innerHTML = `<span></span>${escapeHtml(selected.status)}`;

      grid.innerHTML = deductionTypes.map((type) => {
        const rule = selected.deductions[type.key];
        const method = rule.method === 'percent' ? 'Percentage of illustrative base' : 'Fixed PHP amount';
        const threshold = rule.threshold > 0 ? `₱${moneyFormat.format(rule.threshold)}` : 'None';
        const cap = rule.cap === null ? 'None' : `₱${moneyFormat.format(rule.cap)}`;
        return `<article class="rate-rule-card">
          <h3>${escapeHtml(type.label)}</h3>
          <div class="rate-rule-value">${escapeHtml(formatRuleValue(rule))}</div>
          <div class="rate-rule-method">${method}</div>
          <div class="rate-rule-limits">
            <span>Threshold<strong>${threshold}</strong></span>
            <span>Demo cap<strong>${cap}</strong></span>
          </div>
        </article>`;
      }).join('');

      overtime.innerHTML = `<span class="overtime-detail-icon" aria-hidden="true">×</span>
        <span class="overtime-detail-copy"><strong>Illustrative overtime multiplier</strong><small>${escapeHtml(selected.overtime.eligibility)}</small></span>
        <span class="overtime-detail-value">${moneyFormat.format(selected.overtime.multiplier)}×</span>`;
    };

    const renderRateSets = () => {
      const sorted = [...rateSets].sort((a, b) => b.effectiveFrom.localeCompare(a.effectiveFrom));
      const statusCounts = rateSets.filter((rateSet) => rateSet.status === 'Active').length;
      const nextScheduled = rateSets
        .filter((rateSet) => rateSet.status === 'Scheduled' && rateSet.effectiveFrom >= todayIso())
        .sort((a, b) => a.effectiveFrom.localeCompare(b.effectiveFrom))[0];

      document.querySelector('#rate-set-total').textContent = String(rateSets.length);
      document.querySelector('#rate-set-active').textContent = String(statusCounts);
      document.querySelector('#rate-next-date').textContent = nextScheduled ? formatDate(nextScheduled.effectiveFrom) : 'Not scheduled';
      document.querySelector('#rate-set-count-label').textContent = `${rateSets.length} rate set${rateSets.length === 1 ? '' : 's'}`;
      document.querySelector('#rate-empty-state').hidden = rateSets.length > 0;

      tableBody.innerHTML = sorted.map((rateSet) => {
        const period = `${formatDate(rateSet.effectiveFrom)} – ${formatDate(rateSet.effectiveTo)}`;
        const selectedClass = rateSet.id === selectedSetId ? 'rate-row-selected' : '';
        const statusClass = getStatusClass(rateSet.status);
        const statusAction = rateSet.status === 'Active' ? 'Archive' : 'Activate';
        const actionLabel = statusAction === 'Archive' ? 'Archive' : 'Make active';
        return `<tr class="${selectedClass}">
          <td><span class="rate-set-name-cell"><strong>${escapeHtml(rateSet.name)}</strong><small>Illustrative demo values</small></span></td>
          <td class="rate-period-cell">${escapeHtml(period)}</td>
          <td><span class="rate-rule-count">4 deduction rules + overtime</span></td>
          <td><span class="rate-set-status ${statusClass}"><span></span>${escapeHtml(rateSet.status)}</span></td>
          <td><span class="rate-row-actions">
            <button type="button" class="rate-row-button" data-select-rate="${rateSet.id}" aria-label="View rules for ${escapeHtml(rateSet.name)}">View</button>
            <button type="button" class="rate-row-button" data-edit-rate="${rateSet.id}" aria-label="Edit ${escapeHtml(rateSet.name)}">Edit</button>
            <button type="button" class="rate-row-button muted" data-toggle-rate="${rateSet.id}" aria-label="${actionLabel} ${escapeHtml(rateSet.name)}">${statusAction}</button>
          </span></td>
        </tr>`;
      }).join('');

      renderRateDetails();
    };

    const resetRateForm = () => {
      form.reset();
      fields.id.value = '';
      errorMessage.hidden = true;
      errorMessage.textContent = '';
    };

    const nextEffectiveDate = () => {
      const latestEnd = rateSets
        .map((rateSet) => rateSet.effectiveTo)
        .filter(Boolean)
        .sort()
        .pop();
      if (!latestEnd) return todayIso();
      const [year, month, day] = latestEnd.split('-').map(Number);
      const nextDay = new Date(year, month - 1, day + 1);
      return `${nextDay.getFullYear()}-${String(nextDay.getMonth() + 1).padStart(2, '0')}-${String(nextDay.getDate()).padStart(2, '0')}`;
    };

    const openRateDialog = (rateSet) => {
      resetRateForm();
      document.querySelector('#rate-dialog-title').textContent = rateSet ? 'Edit rate set' : 'Create rate set';
      document.querySelector('#rate-save-button').textContent = rateSet ? 'Save changes' : 'Save rate set';
      if (rateSet) {
        fields.id.value = String(rateSet.id);
        fields.name.value = rateSet.name;
        fields.from.value = rateSet.effectiveFrom;
        fields.to.value = rateSet.effectiveTo;
        fields.status.value = rateSet.status;
        fields.multiplier.value = rateSet.overtime.multiplier;
        deductionTypes.forEach(({ key }) => {
          const rule = rateSet.deductions[key];
          document.querySelector(`#${key}-method`).value = rule.method;
          document.querySelector(`#${key}-value`).value = rule.value;
          document.querySelector(`#${key}-threshold`).value = rule.threshold;
          document.querySelector(`#${key}-cap`).value = rule.cap === null ? '' : rule.cap;
        });
      } else {
        fields.from.value = nextEffectiveDate();
        fields.status.value = 'Draft';
        fields.multiplier.value = '1.25';
        deductionTypes.forEach(({ key }) => {
          document.querySelector(`#${key}-method`).value = 'percent';
          document.querySelector(`#${key}-value`).value = '0';
          document.querySelector(`#${key}-threshold`).value = '0';
          document.querySelector(`#${key}-cap`).value = '';
        });
      }
      dialog.showModal();
      fields.name.focus();
    };

    const closeRateDialog = () => {
      if (dialog.open) dialog.close();
      resetRateForm();
    };

    document.querySelector('[data-open-rate-dialog]').addEventListener('click', () => openRateDialog(null));
    document.querySelectorAll('[data-close-rate-dialog]').forEach((button) => button.addEventListener('click', closeRateDialog));
    dialog.addEventListener('click', (event) => {
      if (event.target === dialog) closeRateDialog();
    });
    form.addEventListener('input', () => {
      errorMessage.hidden = true;
      errorMessage.textContent = '';
    });

    form.addEventListener('submit', (event) => {
      event.preventDefault();
      if (!form.reportValidity()) return;

      const editingId = Number(fields.id.value) || null;
      const name = fields.name.value.trim();
      const start = fields.from.value;
      const end = fields.to.value;
      const multiplier = Number(fields.multiplier.value);
      const duplicateName = rateSets.find((rateSet) =>
        rateSet.id !== editingId && rateSet.name.toLocaleLowerCase() === name.toLocaleLowerCase()
      );

      const failValidation = (message) => {
        errorMessage.textContent = message;
        errorMessage.hidden = false;
      };

      if (duplicateName) {
        failValidation('A rate set with that name already exists in this demo.');
        return;
      }

      if (end && end < start) {
        failValidation('The end date must be the same as or later than the start date.');
        return;
      }

      const rangeEnd = end || '9999-12-31';
      const overlap = rateSets.find((rateSet) => {
        if (rateSet.id === editingId) return false;
        const existingEnd = rateSet.effectiveTo || '9999-12-31';
        return rateSet.effectiveFrom <= rangeEnd && start <= existingEnd;
      });
      if (overlap) {
        failValidation(`This period overlaps "${overlap.name}". Choose non-overlapping effective dates.`);
        return;
      }

      if (!Number.isFinite(multiplier) || multiplier <= 0 || multiplier > 5) {
        failValidation('Enter an overtime multiplier greater than zero and no higher than 5.');
        return;
      }

      const deductions = {};
      for (const { key, label } of deductionTypes) {
        const method = document.querySelector(`#${key}-method`).value;
        const value = Number(document.querySelector(`#${key}-value`).value);
        const threshold = Number(document.querySelector(`#${key}-threshold`).value);
        const capInput = document.querySelector(`#${key}-cap`).value;
        const cap = capInput === '' ? null : Number(capInput);
        if (!Number.isFinite(value) || value < 0 || (method === 'percent' && value > 100)) {
          failValidation(`${label}: enter a non-negative value${method === 'percent' ? ' no higher than 100%' : ''}.`);
          return;
        }
        if (!Number.isFinite(threshold) || threshold < 0 || (cap !== null && (!Number.isFinite(cap) || cap < 0))) {
          failValidation(`${label}: threshold and cap must be zero or greater.`);
          return;
        }
        deductions[key] = makeRule(method, value, threshold, cap);
      }

      const rateSet = {
        id: editingId || nextId++,
        name,
        effectiveFrom: start,
        effectiveTo: end,
        status: fields.status.value,
        deductions,
        overtime: {
          multiplier,
          eligibility: 'Illustrative eligible overtime only. Confirm approved rules with the office before real use.',
        },
      };

      if (rateSet.status === 'Active') {
        rateSets.forEach((existing) => {
          if (existing.id !== rateSet.id && existing.status === 'Active') existing.status = 'Archived';
        });
      }

      if (editingId) {
        rateSets = rateSets.map((existing) => existing.id === editingId ? rateSet : existing);
      } else {
        rateSets = [rateSet, ...rateSets];
      }
      selectedSetId = rateSet.id;
      renderRateSets();
      closeRateDialog();
      showToast(editingId ? 'Rate set updated in this demo.' : 'Rate set created in this demo.');
    });

    tableBody.addEventListener('click', (event) => {
      const selectButton = event.target.closest('[data-select-rate]');
      if (selectButton) {
        selectedSetId = Number(selectButton.dataset.selectRate);
        renderRateSets();
        return;
      }

      const editButton = event.target.closest('[data-edit-rate]');
      if (editButton) {
        const rateSet = rateSets.find((item) => item.id === Number(editButton.dataset.editRate));
        if (rateSet) openRateDialog(rateSet);
        return;
      }

      const statusButton = event.target.closest('[data-toggle-rate]');
      if (!statusButton) return;
      const rateSet = rateSets.find((item) => item.id === Number(statusButton.dataset.toggleRate));
      if (!rateSet) return;

      const activating = rateSet.status !== 'Active';
      const confirmation = activating
        ? `Make "${rateSet.name}" active in this demo? The current active set will be archived.`
        : `Archive "${rateSet.name}" in this demo?`;
      if (!window.confirm(confirmation)) return;

      if (activating) {
        rateSets.forEach((item) => {
          if (item.id !== rateSet.id && item.status === 'Active') item.status = 'Archived';
        });
        rateSet.status = 'Active';
      } else {
        rateSet.status = 'Archived';
      }
      selectedSetId = rateSet.id;
      renderRateSets();
      showToast(`"${rateSet.name}" marked ${rateSet.status.toLocaleLowerCase()} in this demo.`);
    });

    renderRateSets();
  }

  function initializeTimeRecords() {
    const recordsBody = document.querySelector('#time-record-table-body');
    const preview = document.querySelector('#csv-preview');
    const previewBody = document.querySelector('#csv-preview-body');
    const fileInput = document.querySelector('#time-csv-file');
    const dropZone = document.querySelector('#csv-drop-zone');
    if (!recordsBody || !preview || !previewBody || !fileInput || !dropZone) return;

    const employeeByNumber = {
      'PSU-PT-001': { name: 'Alyssa Mendoza', active: true },
      'PSU-PT-002': { name: 'Benjamin Cruz', active: true },
      'PSU-PT-003': { name: 'Camille Reyes', active: true },
      'PSU-PT-004': { name: 'Daniel Flores', active: true },
      'PSU-PT-005': { name: 'Elena Bautista', active: false },
      'PSU-PT-006': { name: 'Francis Villanueva', active: true },
    };

    let records = [
      { id: 1, employeeNo: 'PSU-PT-001', employeeName: 'Alyssa Mendoza', workDate: '2026-11-16', timeIn: '08:00', timeOut: '12:00', breakMinutes: 0 },
      { id: 2, employeeNo: 'PSU-PT-002', employeeName: 'Benjamin Cruz', workDate: '2026-11-16', timeIn: '13:00', timeOut: '17:30', breakMinutes: 30 },
      { id: 3, employeeNo: 'PSU-PT-003', employeeName: 'Camille Reyes', workDate: '2026-11-17', timeIn: '09:00', timeOut: '13:00', breakMinutes: 0 },
      { id: 4, employeeNo: 'PSU-PT-004', employeeName: 'Daniel Flores', workDate: '2026-11-17', timeIn: '13:00', timeOut: '17:00', breakMinutes: 0 },
      { id: 5, employeeNo: 'PSU-PT-006', employeeName: 'Francis Villanueva', workDate: '2026-11-18', timeIn: '08:30', timeOut: '12:30', breakMinutes: 0 },
      { id: 6, employeeNo: 'PSU-PT-001', employeeName: 'Alyssa Mendoza', workDate: '2026-11-18', timeIn: '13:00', timeOut: '17:00', breakMinutes: 0 },
    ];
    let nextRecordId = 7;
    let currentPreview = null;

    const searchInput = document.querySelector('#time-record-search');
    const dateFilter = document.querySelector('#time-date-filter');
    const feedback = document.querySelector('#csv-feedback');
    const moneylessNumber = new Intl.NumberFormat('en-PH', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    const requiredColumns = ['employee_no', 'work_date', 'time_in', 'time_out', 'break_minutes'];
    const sampleCsv = [
      'employee_no,work_date,time_in,time_out,break_minutes',
      'PSU-PT-002,2026-11-19,08:00,12:30,30',
      'PSU-PT-003,2026-11-19,13:00,17:00,0',
      'PSU-PT-005,2026-11-20,08:00,12:00,0',
      'PSU-PT-999,2026-11-20,08:00,12:00,0',
      'PSU-PT-004,2026-11-20,14:00,12:00,0',
      'PSU-PT-002,2026-11-19,08:00,12:30,30',
    ].join('\r\n');

    const escapeHtml = (value) => String(value).replace(/[&<>"']/g, (character) => ({
      '&': '&amp;',
      '<': '&lt;',
      '>': '&gt;',
      '"': '&quot;',
      "'": '&#39;',
    })[character]);

    const formatDate = (dateValue) => {
      const date = new Date(`${dateValue}T12:00:00`);
      return new Intl.DateTimeFormat('en-PH', { month: 'short', day: 'numeric', year: 'numeric' }).format(date);
    };

    const durationMinutes = (record) => {
      const [inHour, inMinute] = record.timeIn.split(':').map(Number);
      const [outHour, outMinute] = record.timeOut.split(':').map(Number);
      return outHour * 60 + outMinute - (inHour * 60 + inMinute) - record.breakMinutes;
    };

    const duplicateKey = (record) => [record.employeeNo, record.workDate, record.timeIn, record.timeOut].join('|');

    const visibleRecords = () => {
      const query = searchInput.value.trim().toLocaleLowerCase();
      const workDate = dateFilter.value;
      return records.filter((record) => {
        const matchesQuery = !query ||
          record.employeeName.toLocaleLowerCase().includes(query) ||
          record.employeeNo.toLocaleLowerCase().includes(query);
        return matchesQuery && (!workDate || record.workDate === workDate);
      }).sort((a, b) => b.workDate.localeCompare(a.workDate) || b.timeIn.localeCompare(a.timeIn));
    };

    const renderRecords = () => {
      const shown = visibleRecords();
      const totalMinutes = records.reduce((sum, record) => sum + durationMinutes(record), 0);
      document.querySelector('#time-total-count').textContent = String(records.length);
      document.querySelector('#time-validated-count').textContent = String(records.length);
      document.querySelector('#time-hours-count').textContent = moneylessNumber.format(totalMinutes / 60);
      document.querySelector('#time-visible-count').textContent = String(shown.length);
      document.querySelector('#time-record-total-footer').textContent = String(records.length);
      document.querySelector('#time-record-range').textContent = shown.length ? `1–${shown.length}` : '0';
      document.querySelector('#time-empty-state').hidden = shown.length > 0;
      recordsBody.closest('.time-record-table-wrap').classList.toggle('has-no-time-results', shown.length === 0);

      recordsBody.innerHTML = shown.map((record) => {
        const initials = record.employeeName.split(/\s+/).slice(0, 2).map((part) => part.charAt(0)).join('').toLocaleUpperCase();
        const netHours = moneylessNumber.format(durationMinutes(record) / 60);
        return `<tr>
          <td><span class="time-person-avatar">${escapeHtml(initials)}</span><span class="time-person-copy"><strong>${escapeHtml(record.employeeName)}</strong><small>${escapeHtml(record.employeeNo)}</small></span></td>
          <td>${escapeHtml(formatDate(record.workDate))}</td>
          <td class="time-value">${escapeHtml(record.timeIn)}</td>
          <td class="time-value">${escapeHtml(record.timeOut)}</td>
          <td>${escapeHtml(record.breakMinutes)} min</td>
          <td class="time-hours">${escapeHtml(netHours)} hrs</td>
          <td><span class="time-record-status"><span></span>Accepted</span></td>
        </tr>`;
      }).join('');
    };

    const setFeedback = (message, isError) => {
      feedback.textContent = message;
      feedback.className = isError ? 'csv-feedback csv-feedback-error' : 'csv-feedback';
      feedback.hidden = !message;
    };

    const parseCsv = (text) => {
      const rows = [];
      let row = [];
      let field = '';
      let quoted = false;
      const input = text.replace(/^\uFEFF/, '');

      for (let index = 0; index < input.length; index += 1) {
        const character = input[index];
        if (quoted) {
          if (character === '"' && input[index + 1] === '"') {
            field += '"';
            index += 1;
          } else if (character === '"') {
            quoted = false;
          } else {
            field += character;
          }
        } else if (character === '"' && field.length === 0) {
          quoted = true;
        } else if (character === ',') {
          row.push(field);
          field = '';
        } else if (character === '\n' || character === '\r') {
          row.push(field);
          rows.push(row);
          row = [];
          field = '';
          if (character === '\r' && input[index + 1] === '\n') index += 1;
        } else {
          field += character;
        }
      }

      if (quoted) throw new Error('The CSV has an unclosed quoted field.');
      row.push(field);
      if (row.some((cell) => cell.trim() !== '')) rows.push(row);
      if (!rows.some((csvRow) => csvRow.some((cell) => cell.trim() !== ''))) throw new Error('The CSV file is empty.');
      return rows;
    };

    const validateCsv = (text) => {
      const parsedRows = parseCsv(text);
      const headers = parsedRows[0].map((header) => header.trim().toLocaleLowerCase());
      const missingColumns = requiredColumns.filter((column) => !headers.includes(column));
      if (missingColumns.length) {
        throw new Error(`Missing required column${missingColumns.length > 1 ? 's' : ''}: ${missingColumns.join(', ')}.`);
      }

      const indexes = Object.fromEntries(requiredColumns.map((column) => [column, headers.indexOf(column)]));
      const seen = new Set(records.map(duplicateKey));
      const accepted = [];
      const rejected = [];
      const dataRows = parsedRows.slice(1);
      const nonEmptyRows = dataRows.filter((row) => row.some((cell) => cell.trim() !== ''));

      dataRows.forEach((row, index) => {
        if (!row.some((cell) => cell.trim() !== '')) return;
        const rowNumber = index + 2;
        const values = Object.fromEntries(requiredColumns.map((column) => [column, (row[indexes[column]] || '').trim()]));
        let reason = '';

        if (row.length > headers.length && row.slice(headers.length).some((value) => value.trim() !== '')) {
          reason = 'This row contains values beyond the CSV header.';
        } else if (requiredColumns.some((column) => values[column] === '')) {
          reason = 'One or more required fields are missing.';
        }

        const employee = employeeByNumber[values.employee_no.toLocaleUpperCase()];
        if (!reason && !employee) reason = 'Employee number was not found in the demo roster.';
        if (!reason && !employee.active) reason = 'This employee is inactive in the demo roster.';

        if (!reason && !/^\d{4}-\d{2}-\d{2}$/.test(values.work_date)) {
          reason = 'Work date must use YYYY-MM-DD format.';
        }
        if (!reason) {
          const parsedDate = new Date(`${values.work_date}T00:00:00Z`);
          if (Number.isNaN(parsedDate.getTime()) || parsedDate.toISOString().slice(0, 10) !== values.work_date) {
            reason = 'Work date is not a valid calendar date.';
          }
        }

        const validTime = (time) => /^(?:[01]\d|2[0-3]):[0-5]\d$/.test(time);
        if (!reason && (!validTime(values.time_in) || !validTime(values.time_out))) {
          reason = 'Time values must use 24-hour HH:MM format.';
        }

        const breakMinutes = Number(values.break_minutes);
        if (!reason && (!/^\d+$/.test(values.break_minutes) || !Number.isSafeInteger(breakMinutes))) {
          reason = 'Break minutes must be a whole non-negative number.';
        }

        let elapsedMinutes = 0;
        if (!reason) {
          const [inHour, inMinute] = values.time_in.split(':').map(Number);
          const [outHour, outMinute] = values.time_out.split(':').map(Number);
          elapsedMinutes = outHour * 60 + outMinute - (inHour * 60 + inMinute);
          if (elapsedMinutes <= 0) reason = 'Clock-out must be later than clock-in on the same day.';
          else if (breakMinutes >= elapsedMinutes) reason = 'Break minutes must be less than the recorded shift duration.';
        }

        const record = {
          employeeNo: values.employee_no.toLocaleUpperCase(),
          employeeName: employee ? employee.name : 'Unknown employee',
          workDate: values.work_date,
          timeIn: values.time_in,
          timeOut: values.time_out,
          breakMinutes,
        };

        if (!reason && seen.has(duplicateKey(record))) reason = 'Duplicate employee/date/time record detected.';
        if (reason) {
          rejected.push({ rowNumber, values, reason });
        } else {
          seen.add(duplicateKey(record));
          accepted.push({ rowNumber, record });
        }
      });

      return { accepted, rejected, total: nonEmptyRows.length };
    };

    const renderPreview = (result, filename) => {
      currentPreview = result;
      document.querySelector('#csv-preview-filename').textContent = filename;
      document.querySelector('#preview-total').textContent = String(result.total);
      document.querySelector('#preview-accepted').textContent = String(result.accepted.length);
      document.querySelector('#preview-rejected').textContent = String(result.rejected.length);
      document.querySelector('#import-accepted-button').disabled = result.accepted.length === 0;
      preview.hidden = false;
      setFeedback('', false);

      const acceptedRows = result.accepted.map(({ rowNumber, record }) => ({
        rowNumber,
        employeeNo: record.employeeNo,
        workDate: record.workDate,
        timeIn: record.timeIn,
        timeOut: record.timeOut,
        breakMinutes: record.breakMinutes,
        accepted: true,
        message: 'Ready to import',
      }));
      const rejectedRows = result.rejected.map(({ rowNumber, values, reason }) => ({
        rowNumber,
        employeeNo: values.employee_no,
        workDate: values.work_date,
        timeIn: values.time_in,
        timeOut: values.time_out,
        breakMinutes: values.break_minutes,
        accepted: false,
        message: reason,
      }));
      const allRows = [...acceptedRows, ...rejectedRows].sort((a, b) => a.rowNumber - b.rowNumber);

      previewBody.innerHTML = allRows.map((row) => {
        const validationClass = row.accepted ? 'preview-result-ready' : 'preview-result-rejected';
        const label = row.accepted ? 'Ready' : 'Rejected';
        return `<tr>
          <td>${row.rowNumber}</td>
          <td>${escapeHtml(row.employeeNo || '—')}</td>
          <td>${escapeHtml(row.workDate || '—')}</td>
          <td>${escapeHtml(row.timeIn || '—')}</td>
          <td>${escapeHtml(row.timeOut || '—')}</td>
          <td>${escapeHtml(row.breakMinutes === '' ? '—' : row.breakMinutes)}</td>
          <td><span class="preview-result ${validationClass}">${label}</span><small class="preview-result-message">${escapeHtml(row.message)}</small></td>
        </tr>`;
      }).join('');
      preview.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    };

    const previewCsv = (text, filename) => {
      try {
        const result = validateCsv(text);
        renderPreview(result, filename);
      } catch (error) {
        preview.hidden = true;
        previewBody.innerHTML = '';
        document.querySelector('#import-accepted-button').disabled = true;
        currentPreview = null;
        const message = error instanceof Error ? error.message : 'The CSV could not be read.';
        setFeedback(message, true);
      }
    };

    const readFile = async (file) => {
      if (!file) return;
      preview.hidden = true;
      previewBody.innerHTML = '';
      document.querySelector('#import-accepted-button').disabled = true;
      currentPreview = null;
      if (!file.name.toLocaleLowerCase().endsWith('.csv') && file.type !== 'text/csv') {
        setFeedback('Choose a .csv file to preview.', true);
        return;
      }
      if (file.size > 2 * 1024 * 1024) {
        setFeedback('This file is larger than the 2 MB demo limit.', true);
        return;
      }

      setFeedback('Reading CSV locally in your browser…', false);
      try {
        const text = await file.text();
        previewCsv(text, file.name);
      } catch (error) {
        const message = error instanceof Error ? error.message : 'The selected CSV could not be read.';
        setFeedback(`Could not read the selected file: ${message}`, true);
      }
    };

    document.querySelector('[data-trigger-file]').addEventListener('click', () => fileInput.click());
    fileInput.addEventListener('change', () => {
      readFile(fileInput.files[0]);
      fileInput.value = '';
    });

    dropZone.addEventListener('dragover', (event) => {
      event.preventDefault();
      dropZone.classList.add('csv-drop-active');
    });
    dropZone.addEventListener('dragleave', (event) => {
      if (!dropZone.contains(event.relatedTarget)) dropZone.classList.remove('csv-drop-active');
    });
    dropZone.addEventListener('drop', (event) => {
      event.preventDefault();
      dropZone.classList.remove('csv-drop-active');
      readFile(event.dataTransfer.files[0]);
    });

    document.querySelector('[data-load-sample-csv]').addEventListener('click', () => {
      fileInput.value = '';
      previewCsv(sampleCsv, 'fictional_sample_time_records.csv');
    });

    document.querySelector('[data-download-csv-template]').addEventListener('click', () => {
      const csv = `${requiredColumns.join(',')}\r\n`;
      const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' }));
      const download = document.createElement('a');
      download.href = url;
      download.download = 'time-record-template.csv';
      document.body.append(download);
      download.click();
      download.remove();
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
      showToast('Downloaded a blank CSV template.');
    });

    document.querySelector('[data-reset-preview]').addEventListener('click', () => {
      preview.hidden = true;
      previewBody.innerHTML = '';
      document.querySelector('#import-accepted-button').disabled = true;
      currentPreview = null;
      setFeedback('', false);
    });

    document.querySelector('[data-import-accepted]').addEventListener('click', () => {
      if (!currentPreview || currentPreview.accepted.length === 0) return;
      const acceptedRecords = currentPreview.accepted.map(({ record }) => ({ ...record, id: nextRecordId++ }));
      records = [...acceptedRecords, ...records];
      const importedCount = acceptedRecords.length;
      preview.hidden = true;
      previewBody.innerHTML = '';
      document.querySelector('#import-accepted-button').disabled = true;
      currentPreview = null;
      setFeedback('', false);
      renderRecords();
      showToast(`Imported ${importedCount} accepted time record${importedCount === 1 ? '' : 's'} into this demo.`);
    });

    [searchInput, dateFilter].forEach((control) => {
      control.addEventListener('input', renderRecords);
      control.addEventListener('change', renderRecords);
    });
    document.querySelector('[data-clear-time-filters]').addEventListener('click', () => {
      searchInput.value = '';
      dateFilter.value = '';
      renderRecords();
      searchInput.focus();
    });

    renderRecords();
  }

  function initializePayrollComputation() {
    const periodSelect = document.querySelector('#payroll-period');
    const rateSelect = document.querySelector('#payroll-rate-set');
    const computeButton = document.querySelector('#payroll-compute-button');
    const resetButton = document.querySelector('#payroll-reset-button');
    const tableBody = document.querySelector('#payroll-breakdown-body');
    const tableFooter = document.querySelector('#payroll-breakdown-footer');
    if (!periodSelect || !rateSelect || !computeButton || !resetButton || !tableBody || !tableFooter) return;

    const employees = [
      { number: 'PSU-PT-001', name: 'Alyssa Mendoza', rate: 110, status: 'Active' },
      { number: 'PSU-PT-002', name: 'Benjamin Cruz', rate: 125, status: 'Active' },
      { number: 'PSU-PT-003', name: 'Camille Reyes', rate: 105, status: 'Active' },
      { number: 'PSU-PT-004', name: 'Daniel Flores', rate: 115, status: 'Active' },
      { number: 'PSU-PT-005', name: 'Elena Bautista', rate: 100, status: 'Inactive' },
      { number: 'PSU-PT-006', name: 'Francis Villanueva', rate: 110, status: 'Active' },
    ];
    const records = [
      { employeeNo: 'PSU-PT-001', workDate: '2026-11-16', timeIn: '08:00', timeOut: '12:00', breakMinutes: 0 },
      { employeeNo: 'PSU-PT-002', workDate: '2026-11-16', timeIn: '13:00', timeOut: '17:30', breakMinutes: 30 },
      { employeeNo: 'PSU-PT-003', workDate: '2026-11-17', timeIn: '09:00', timeOut: '13:00', breakMinutes: 0 },
      { employeeNo: 'PSU-PT-004', workDate: '2026-11-17', timeIn: '13:00', timeOut: '17:00', breakMinutes: 0 },
      { employeeNo: 'PSU-PT-006', workDate: '2026-11-18', timeIn: '08:30', timeOut: '12:30', breakMinutes: 0 },
      { employeeNo: 'PSU-PT-001', workDate: '2026-11-18', timeIn: '13:00', timeOut: '17:00', breakMinutes: 0 },
    ];
    const periods = {
      'nov-16-30-2026': { start: '2026-11-16', end: '2026-11-30' },
      'nov-01-15-2026': { start: '2026-11-01', end: '2026-11-15' },
      'jan-01-15-2027': { start: '2027-01-01', end: '2027-01-15' },
    };
    const rateSets = [
      {
        id: '2025-demo',
        name: '2025 Demo Rate Set',
        effectiveFrom: '2025-01-01',
        effectiveTo: '2025-12-31',
        status: 'Archived',
        deductions: {
          sss: { method: 'percent', value: 4, threshold: 0, cap: 850 },
          philhealth: { method: 'percent', value: 1.8, threshold: 0, cap: 900 },
          pagibig: { method: 'fixed', value: 90, threshold: 0, cap: 90 },
          tax: { method: 'percent', value: 0, threshold: 18000, cap: 800 },
        },
      },
      {
        id: '2026-illustrative',
        name: '2026 Illustrative Set',
        effectiveFrom: '2026-01-01',
        effectiveTo: '2026-12-31',
        status: 'Active',
        deductions: {
          sss: { method: 'percent', value: 4.5, threshold: 0, cap: 900 },
          philhealth: { method: 'percent', value: 2, threshold: 0, cap: 1000 },
          pagibig: { method: 'fixed', value: 100, threshold: 0, cap: 100 },
          tax: { method: 'percent', value: 1.5, threshold: 20000, cap: 1000 },
        },
      },
      {
        id: '2027-draft',
        name: '2027 Draft Rules',
        effectiveFrom: '2027-01-01',
        effectiveTo: '2027-12-31',
        status: 'Scheduled',
        deductions: {
          sss: { method: 'percent', value: 5, threshold: 0, cap: 950 },
          philhealth: { method: 'percent', value: 2.2, threshold: 0, cap: 1050 },
          pagibig: { method: 'fixed', value: 100, threshold: 0, cap: 100 },
          tax: { method: 'percent', value: 1.5, threshold: 22000, cap: 1100 },
        },
      },
    ];
    const summary = {
      employees: document.querySelector('#payroll-employee-count'),
      gross: document.querySelector('#payroll-gross-total'),
      deductions: document.querySelector('#payroll-deduction-total'),
      net: document.querySelector('#payroll-net-total'),
      inputStatus: document.querySelector('#payroll-input-status'),
      feedback: document.querySelector('#payroll-feedback'),
      caption: document.querySelector('#payroll-breakdown-caption'),
      resultStatus: document.querySelector('#payroll-result-status'),
    };
    const moneyFormat = new Intl.NumberFormat('en-PH', {
      style: 'currency',
      currency: 'PHP',
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    });
    const hoursFormat = new Intl.NumberFormat('en-PH', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    const roundMoney = (amount) => Math.round((amount + Number.EPSILON) * 100) / 100;
    let calculation = null;

    const escapeHtml = (value) => String(value).replace(/[&<>"']/g, (character) => ({
      '&': '&amp;',
      '<': '&lt;',
      '>': '&gt;',
      '"': '&quot;',
      "'": '&#39;',
    })[character]);

    const getPeriod = () => periods[periodSelect.value];
    const getPeriodRecords = () => {
      const period = getPeriod();
      return records.filter((record) => record.workDate >= period.start && record.workDate <= period.end);
    };
    const getApplicableRateSets = () => {
      const period = getPeriod();
      return rateSets.filter((rateSet) =>
        rateSet.effectiveFrom <= period.start && rateSet.effectiveTo >= period.end
      );
    };

    const setFeedback = (message, isError) => {
      summary.feedback.textContent = message;
      summary.feedback.className = isError ? 'payroll-feedback payroll-feedback-error' : 'payroll-feedback';
      summary.feedback.hidden = !message;
    };

    const clearCalculation = () => {
      calculation = null;
      summary.employees.textContent = '—';
      summary.gross.textContent = '—';
      summary.deductions.textContent = '—';
      summary.net.textContent = '—';
      summary.caption.textContent = 'Run the calculation to preview per-employee gross pay, deductions, and net pay.';
      summary.resultStatus.textContent = 'No calculation run yet.';
      tableBody.innerHTML = '<tr class="payroll-empty-row"><td colspan="10">Choose a period with sample time records, then select Compute payroll.</td></tr>';
      tableFooter.hidden = true;
      tableFooter.innerHTML = '';
      resetButton.disabled = true;
    };

    const updateInputs = () => {
      clearCalculation();
      setFeedback('', false);
      const applicableRateSets = getApplicableRateSets();
      rateSelect.innerHTML = applicableRateSets.length
        ? applicableRateSets.map((rateSet) =>
          `<option value="${escapeHtml(rateSet.id)}">${escapeHtml(rateSet.name)} · ${escapeHtml(rateSet.status)}</option>`
        ).join('')
        : '<option value="">No effective rate set for this period</option>';
      rateSelect.disabled = applicableRateSets.length === 0;

      const periodRecords = getPeriodRecords();
      const employeeCount = new Set(periodRecords.map((record) => record.employeeNo)).size;
      if (periodRecords.length) {
        summary.inputStatus.textContent = `${periodRecords.length} validated sample shift${periodRecords.length === 1 ? '' : 's'} across ${employeeCount} employee${employeeCount === 1 ? '' : 's'} for this period.`;
      } else {
        summary.inputStatus.textContent = 'No validated sample time records are available for this period.';
      }
      computeButton.disabled = periodRecords.length === 0 || applicableRateSets.length === 0;
    };

    const calculateDeduction = (grossPay, rule) => {
      if (grossPay < rule.threshold) return 0;
      const amount = rule.method === 'percent'
        ? grossPay * rule.value / 100
        : rule.value;
      return roundMoney(rule.cap === null ? amount : Math.min(amount, rule.cap));
    };

    const computePayroll = () => {
      const period = getPeriod();
      const rateSet = getApplicableRateSets().find((item) => item.id === rateSelect.value);
      if (!rateSet) {
        setFeedback('No rate set covers the entire selected payroll period. Choose a period with an effective demo rate set.', true);
        return;
      }

      const periodRecords = getPeriodRecords();
      if (!periodRecords.length) {
        setFeedback('No validated sample time records match the selected period. No calculation was produced.', true);
        return;
      }

      const groupedRecords = new Map();
      for (const record of periodRecords) {
        const employee = employees.find((item) => item.number === record.employeeNo);
        if (!employee || employee.status !== 'Active') {
          setFeedback(`Cannot calculate payroll: ${record.employeeNo} is missing from the active demo employee roster.`, true);
          return;
        }
        if (!Number.isFinite(employee.rate) || employee.rate <= 0) {
          setFeedback(`Cannot calculate payroll: ${employee.number} has no valid hourly demo rate.`, true);
          return;
        }

        const [inHour, inMinute] = record.timeIn.split(':').map(Number);
        const [outHour, outMinute] = record.timeOut.split(':').map(Number);
        const shiftMinutes = outHour * 60 + outMinute - (inHour * 60 + inMinute) - record.breakMinutes;
        if (!Number.isSafeInteger(shiftMinutes) || shiftMinutes <= 0) {
          setFeedback(`Cannot calculate payroll: ${employee.number} has an invalid validated shift duration.`, true);
          return;
        }

        const employeeTotal = groupedRecords.get(employee.number) || {
          employee,
          minutes: 0,
          grossPay: 0,
        };
        employeeTotal.minutes += shiftMinutes;
        groupedRecords.set(employee.number, employeeTotal);
      }

      const rows = [...groupedRecords.values()].map(({ employee, minutes }) => {
        const hours = minutes / 60;
        const grossPay = roundMoney(hours * employee.rate);
        const sss = calculateDeduction(grossPay, rateSet.deductions.sss);
        const philhealth = calculateDeduction(grossPay, rateSet.deductions.philhealth);
        const pagibig = calculateDeduction(grossPay, rateSet.deductions.pagibig);
        const tax = calculateDeduction(grossPay, rateSet.deductions.tax);
        const totalDeductions = roundMoney(sss + philhealth + pagibig + tax);
        return {
          employee,
          hours,
          grossPay,
          sss,
          philhealth,
          pagibig,
          tax,
          totalDeductions,
          netPay: roundMoney(grossPay - totalDeductions),
        };
      }).sort((a, b) => a.employee.name.localeCompare(b.employee.name));

      const totals = rows.reduce((result, row) => ({
        hours: result.hours + row.hours,
        grossPay: roundMoney(result.grossPay + row.grossPay),
        sss: roundMoney(result.sss + row.sss),
        philhealth: roundMoney(result.philhealth + row.philhealth),
        pagibig: roundMoney(result.pagibig + row.pagibig),
        tax: roundMoney(result.tax + row.tax),
        deductions: roundMoney(result.deductions + row.totalDeductions),
        netPay: roundMoney(result.netPay + row.netPay),
      }), {
        hours: 0,
        grossPay: 0,
        sss: 0,
        philhealth: 0,
        pagibig: 0,
        tax: 0,
        deductions: 0,
        netPay: 0,
      });

      calculation = { rows, totals, period, rateSet };
      summary.employees.textContent = String(rows.length);
      summary.gross.textContent = moneyFormat.format(totals.grossPay);
      summary.deductions.textContent = moneyFormat.format(totals.deductions);
      summary.net.textContent = moneyFormat.format(totals.netPay);
      summary.caption.textContent = `${periodRecords.length} validated sample shift${periodRecords.length === 1 ? '' : 's'} · ${rateSet.name} · effective ${rateSet.effectiveFrom} to ${rateSet.effectiveTo}.`;
      summary.resultStatus.textContent = `Calculated ${hoursFormat.format(totals.hours)} regular hours across ${rows.length} employees. Preview only; not saved.`;
      tableBody.innerHTML = rows.map((row) => `<tr>
        <td><span class="payroll-person-copy"><strong>${escapeHtml(row.employee.name)}</strong><small>${escapeHtml(row.employee.number)}</small></span></td>
        <td class="payroll-numeric">${hoursFormat.format(row.hours)}</td>
        <td class="payroll-numeric">${moneyFormat.format(row.employee.rate)}</td>
        <td class="payroll-numeric payroll-emphasis">${moneyFormat.format(row.grossPay)}</td>
        <td class="payroll-numeric">${moneyFormat.format(row.sss)}</td>
        <td class="payroll-numeric">${moneyFormat.format(row.philhealth)}</td>
        <td class="payroll-numeric">${moneyFormat.format(row.pagibig)}</td>
        <td class="payroll-numeric">${moneyFormat.format(row.tax)}</td>
        <td class="payroll-numeric">${moneyFormat.format(row.totalDeductions)}</td>
        <td class="payroll-numeric payroll-emphasis">${moneyFormat.format(row.netPay)}</td>
      </tr>`).join('');
      tableFooter.innerHTML = `<tr>
        <th scope="row">TOTAL</th>
        <td class="payroll-numeric">${hoursFormat.format(totals.hours)}</td>
        <td>—</td>
        <td class="payroll-numeric">${moneyFormat.format(totals.grossPay)}</td>
        <td class="payroll-numeric">${moneyFormat.format(totals.sss)}</td>
        <td class="payroll-numeric">${moneyFormat.format(totals.philhealth)}</td>
        <td class="payroll-numeric">${moneyFormat.format(totals.pagibig)}</td>
        <td class="payroll-numeric">${moneyFormat.format(totals.tax)}</td>
        <td class="payroll-numeric">${moneyFormat.format(totals.deductions)}</td>
        <td class="payroll-numeric">${moneyFormat.format(totals.netPay)}</td>
      </tr>`;
      tableFooter.hidden = false;
      resetButton.disabled = false;
      setFeedback('', false);
      showToast('Payroll calculation preview completed in this browser. No run was saved.');
    };

    periodSelect.addEventListener('change', updateInputs);
    rateSelect.addEventListener('change', () => {
      clearCalculation();
      setFeedback('', false);
    });
    computeButton.addEventListener('click', computePayroll);
    resetButton.addEventListener('click', () => {
      clearCalculation();
      setFeedback('', false);
    });

    updateInputs();
  }

  function initializePayrollReview() {
    const tableBody = document.querySelector('#review-run-table-body');
    const dialog = document.querySelector('#payroll-review-dialog');
    const returnForm = document.querySelector('#review-return-form');
    if (!tableBody || !dialog || !returnForm) return;

    const makeLine = (employeeNo, name, hours, grossPay, sss, philhealth, pagibig, tax, totalDeductions, netPay) => ({
      employeeNo,
      name,
      hours,
      grossPay,
      sss,
      philhealth,
      pagibig,
      tax,
      totalDeductions,
      netPay,
    });
    let runs = [
      {
        id: 'PR-2026-011',
        period: 'Nov 16–30, 2026',
        employeeCount: 5,
        grossPay: 2700,
        deductions: 675.5,
        netPay: 2024.5,
        preparedBy: 'Maria Clara',
        preparedOn: 'Nov 30, 2026',
        rateSet: '2026 Illustrative Set',
        status: 'In Review',
        reviewNote: '',
        rows: [
          makeLine('PSU-PT-001', 'Alyssa Mendoza', 8, 880, 39.6, 17.6, 100, 0, 157.2, 722.8),
          makeLine('PSU-PT-002', 'Benjamin Cruz', 4, 500, 22.5, 10, 100, 0, 132.5, 367.5),
          makeLine('PSU-PT-003', 'Camille Reyes', 4, 420, 18.9, 8.4, 100, 0, 127.3, 292.7),
          makeLine('PSU-PT-004', 'Daniel Flores', 4, 460, 20.7, 9.2, 100, 0, 129.9, 330.1),
          makeLine('PSU-PT-006', 'Francis Villanueva', 4, 440, 19.8, 8.8, 100, 0, 128.6, 311.4),
        ],
      },
      {
        id: 'PR-2026-010',
        period: 'Nov 1–15, 2026',
        employeeCount: 3,
        grossPay: 3410,
        deductions: 521.65,
        netPay: 2888.35,
        preparedBy: 'Ana Reyes',
        preparedOn: 'Nov 15, 2026',
        rateSet: '2026 Illustrative Set',
        status: 'Approved',
        reviewNote: 'Approved by Jose Ramos after review on Nov 15, 2026.',
        rows: [
          makeLine('PSU-PT-001', 'Alyssa Mendoza', 12, 1320, 59.4, 26.4, 100, 0, 185.8, 1134.2),
          makeLine('PSU-PT-002', 'Benjamin Cruz', 10, 1250, 56.25, 25, 100, 0, 181.25, 1068.75),
          makeLine('PSU-PT-003', 'Camille Reyes', 8, 840, 37.8, 16.8, 100, 0, 154.6, 685.4),
        ],
      },
      {
        id: 'PR-2026-009',
        period: 'Oct 16–31, 2026',
        employeeCount: 2,
        grossPay: 1130,
        deductions: 273.45,
        netPay: 856.55,
        preparedBy: 'Maria Clara',
        preparedOn: 'Oct 31, 2026',
        rateSet: '2026 Illustrative Set',
        status: 'Returned',
        reviewNote: 'Returned by Jose Ramos: Please reconcile the missing shift entry before resubmitting this demo run.',
        rows: [
          makeLine('PSU-PT-004', 'Daniel Flores', 6, 690, 31.05, 13.8, 100, 0, 144.85, 545.15),
          makeLine('PSU-PT-006', 'Francis Villanueva', 4, 440, 19.8, 8.8, 100, 0, 128.6, 311.4),
        ],
      },
    ];

    const searchInput = document.querySelector('#review-search');
    const statusFilter = document.querySelector('#review-status-filter');
    const emptyState = document.querySelector('#review-empty-state');
    const reviewActions = document.querySelector('#review-dialog-actions');
    const approvalConfirmation = document.querySelector('#review-approval-confirm');
    const existingNote = document.querySelector('#review-existing-note');
    const returnNote = document.querySelector('#review-return-note');
    const selected = {
      id: null,
      pendingCount: document.querySelector('#review-pending-count'),
      approvedCount: document.querySelector('#review-approved-count'),
      returnedCount: document.querySelector('#review-returned-count'),
      pendingTotal: document.querySelector('#review-pending-total'),
      visibleCount: document.querySelector('#review-visible-count'),
      totalCount: document.querySelector('#review-total-count'),
    };
    const moneyFormat = new Intl.NumberFormat('en-PH', {
      style: 'currency',
      currency: 'PHP',
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    });
    const hoursFormat = new Intl.NumberFormat('en-PH', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    const escapeHtml = (value) => String(value).replace(/[&<>"']/g, (character) => ({
      '&': '&amp;',
      '<': '&lt;',
      '>': '&gt;',
      '"': '&quot;',
      "'": '&#39;',
    })[character]);
    const statusClass = (status) => `review-status-${status.toLocaleLowerCase().replace(/\s+/g, '-')}`;

    const visibleRuns = () => {
      const query = searchInput.value.trim().toLocaleLowerCase();
      const status = statusFilter.value;
      return runs.filter((run) => {
        const matchesQuery = !query ||
          [run.id, run.period, run.preparedBy, run.status].some((value) => value.toLocaleLowerCase().includes(query));
        return matchesQuery && (!status || run.status === status);
      });
    };

    const renderRuns = () => {
      const shown = visibleRuns();
      const pendingRuns = runs.filter((run) => run.status === 'In Review');
      selected.pendingCount.textContent = String(pendingRuns.length);
      selected.approvedCount.textContent = String(runs.filter((run) => run.status === 'Approved').length);
      selected.returnedCount.textContent = String(runs.filter((run) => run.status === 'Returned').length);
      selected.pendingTotal.textContent = moneyFormat.format(
        pendingRuns.reduce((total, run) => total + run.netPay, 0)
      );
      selected.visibleCount.textContent = String(shown.length);
      selected.totalCount.textContent = String(runs.length);
      emptyState.hidden = shown.length > 0;
      tableBody.closest('.review-table-wrap').classList.toggle('has-no-review-results', shown.length === 0);

      tableBody.innerHTML = shown.map((run) => {
        const action = run.status === 'In Review' ? 'Review' : 'Details';
        return `<tr>
          <td><span class="review-run-id">${escapeHtml(run.id)}</span></td>
          <td>${escapeHtml(run.period)}</td>
          <td class="review-numeric">${run.employeeCount}</td>
          <td class="review-numeric">${moneyFormat.format(run.grossPay)}</td>
          <td class="review-numeric review-emphasis">${moneyFormat.format(run.netPay)}</td>
          <td>${escapeHtml(run.preparedBy)}</td>
          <td><span class="review-status ${statusClass(run.status)}"><span></span>${escapeHtml(run.status)}</span></td>
          <td><button class="review-open-button" type="button" data-open-review="${escapeHtml(run.id)}">${action}</button></td>
        </tr>`;
      }).join('');
    };

    const setDecisionPanels = (showApproval, showReturn) => {
      approvalConfirmation.hidden = !showApproval;
      returnForm.hidden = !showReturn;
      reviewActions.hidden = showApproval || showReturn;
    };

    const openReview = (run) => {
      selected.id = run.id;
      document.querySelector('#review-dialog-title').textContent = run.id;
      document.querySelector('#review-dialog-subtitle').textContent = `${run.employeeCount} employees · Prepared ${run.preparedOn}`;
      document.querySelector('#review-detail-period').textContent = run.period;
      document.querySelector('#review-detail-preparer').textContent = run.preparedBy;
      document.querySelector('#review-detail-rates').textContent = run.rateSet;
      const statusElement = document.querySelector('#review-detail-status');
      statusElement.textContent = run.status;
      statusElement.className = `review-detail-status ${statusClass(run.status)}`;
      document.querySelector('#review-detail-employee-count').textContent = String(run.employeeCount);
      document.querySelector('#review-detail-gross').textContent = moneyFormat.format(run.grossPay);
      document.querySelector('#review-detail-deductions').textContent = moneyFormat.format(run.deductions);
      document.querySelector('#review-detail-net').textContent = moneyFormat.format(run.netPay);
      document.querySelector('#review-detail-table-body').innerHTML = run.rows.map((row) => `<tr>
        <td><span class="review-detail-person"><strong>${escapeHtml(row.name)}</strong><small>${escapeHtml(row.employeeNo)}</small></span></td>
        <td>${hoursFormat.format(row.hours)}</td>
        <td>${moneyFormat.format(row.grossPay)}</td>
        <td>${moneyFormat.format(row.sss)}</td>
        <td>${moneyFormat.format(row.philhealth)}</td>
        <td>${moneyFormat.format(row.pagibig)}</td>
        <td>${moneyFormat.format(row.tax)}</td>
        <td>${moneyFormat.format(row.netPay)}</td>
      </tr>`).join('');
      existingNote.textContent = run.reviewNote;
      existingNote.hidden = !run.reviewNote;
      existingNote.classList.toggle('review-existing-note-returned', run.status === 'Returned');
      setDecisionPanels(false, false);
      reviewActions.hidden = run.status !== 'In Review';
      returnNote.value = '';
      returnNote.setCustomValidity('');
      dialog.showModal();
    };

    const closeReview = () => {
      if (dialog.open) dialog.close();
      selected.id = null;
      returnNote.value = '';
      returnNote.setCustomValidity('');
      setDecisionPanels(false, false);
    };

    const updateSelectedRun = (status, note) => {
      const run = runs.find((item) => item.id === selected.id);
      if (!run || run.status !== 'In Review') return false;
      run.status = status;
      run.reviewNote = note;
      return true;
    };

    tableBody.addEventListener('click', (event) => {
      const button = event.target.closest('[data-open-review]');
      if (!button) return;
      const run = runs.find((item) => item.id === button.dataset.openReview);
      if (run) openReview(run);
    });

    [searchInput, statusFilter].forEach((control) => {
      control.addEventListener('input', renderRuns);
      control.addEventListener('change', renderRuns);
    });
    document.querySelectorAll('[data-clear-review-filters]').forEach((button) => {
      button.addEventListener('click', () => {
        searchInput.value = '';
        statusFilter.value = '';
        renderRuns();
        searchInput.focus();
      });
    });

    document.querySelectorAll('[data-close-review]').forEach((button) => button.addEventListener('click', closeReview));
    dialog.addEventListener('click', (event) => {
      if (event.target === dialog) closeReview();
    });

    document.querySelector('[data-start-approve]').addEventListener('click', () => setDecisionPanels(true, false));
    document.querySelector('[data-cancel-approve]').addEventListener('click', () => setDecisionPanels(false, false));
    document.querySelector('[data-confirm-approve]').addEventListener('click', () => {
      if (!updateSelectedRun('Approved', `Approved by Jose Ramos on ${new Intl.DateTimeFormat('en-PH', {
        month: 'short',
        day: 'numeric',
        year: 'numeric',
      }).format(new Date())}.`)) return;
      closeReview();
      renderRuns();
      showToast('Payroll run approved in this demo. No payment was made.');
    });

    document.querySelector('[data-start-return]').addEventListener('click', () => {
      setDecisionPanels(false, true);
      returnNote.focus();
    });
    document.querySelector('[data-cancel-return]').addEventListener('click', () => setDecisionPanels(false, false));
    returnNote.addEventListener('input', () => returnNote.setCustomValidity(''));
    returnForm.addEventListener('submit', (event) => {
      event.preventDefault();
      const note = returnNote.value.trim();
      if (note.length < 10) {
        returnNote.setCustomValidity('Enter at least 10 non-space characters to explain what needs correction.');
        returnNote.reportValidity();
        return;
      }
      returnNote.setCustomValidity('');
      if (!updateSelectedRun('Returned', `Returned by Jose Ramos: ${note}`)) return;
      closeReview();
      renderRuns();
      showToast('Payroll run returned to the preparer in this demo.');
    });

    renderRuns();
  }

  function initializePayrollRecords() {
    const runSelect = document.querySelector('#payslip-run-select');
    const payslipBody = document.querySelector('#payslip-list-body');
    const registerBody = document.querySelector('#payroll-register-body');
    const registerFooter = document.querySelector('#payroll-register-footer');
    const dialog = document.querySelector('#payslip-dialog');
    if (!runSelect || !payslipBody || !registerBody || !registerFooter || !dialog) return;

    const makeEmployee = (employeeNo, name, hours, rate, grossPay, sss, philhealth, pagibig, tax) => {
      const deductions = sss + philhealth + pagibig + tax;
      return {
        employeeNo,
        name,
        hours,
        rate,
        grossPay,
        sss,
        philhealth,
        pagibig,
        tax,
        deductions,
        netPay: grossPay - deductions,
      };
    };
    const runs = [
      {
        id: 'PR-2026-010',
        period: 'Nov 1–15, 2026',
        status: 'Approved',
        employees: [
          makeEmployee('PSU-PT-001', 'Alyssa Mendoza', 12, 110, 1320, 59.4, 26.4, 100, 0),
          makeEmployee('PSU-PT-002', 'Benjamin Cruz', 10, 125, 1250, 56.25, 25, 100, 0),
          makeEmployee('PSU-PT-003', 'Camille Reyes', 8, 105, 840, 37.8, 16.8, 100, 0),
        ],
      },
      {
        id: 'PR-2026-008',
        period: 'Oct 1–15, 2026',
        status: 'Approved',
        employees: [
          makeEmployee('PSU-PT-001', 'Alyssa Mendoza', 6, 110, 660, 29.7, 13.2, 100, 0),
          makeEmployee('PSU-PT-004', 'Daniel Flores', 5, 115, 575, 25.88, 11.5, 100, 0),
        ],
      },
    ];
    const approvedRuns = runs.filter((run) => run.status === 'Approved');
    const moneyFormat = new Intl.NumberFormat('en-PH', {
      style: 'currency',
      currency: 'PHP',
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    });
    const hoursFormat = new Intl.NumberFormat('en-PH', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    const escapeHtml = (value) => String(value).replace(/[&<>"']/g, (character) => ({
      '&': '&amp;',
      '<': '&lt;',
      '>': '&gt;',
      '"': '&quot;',
      "'": '&#39;',
    })[character]);

    const getSelectedRun = () => approvedRuns.find((run) => run.id === runSelect.value);
    const getTotals = (employees) => employees.reduce((totals, employee) => ({
      hours: totals.hours + employee.hours,
      grossPay: totals.grossPay + employee.grossPay,
      sss: totals.sss + employee.sss,
      philhealth: totals.philhealth + employee.philhealth,
      pagibig: totals.pagibig + employee.pagibig,
      tax: totals.tax + employee.tax,
      deductions: totals.deductions + employee.deductions,
      netPay: totals.netPay + employee.netPay,
    }), {
      hours: 0,
      grossPay: 0,
      sss: 0,
      philhealth: 0,
      pagibig: 0,
      tax: 0,
      deductions: 0,
      netPay: 0,
    });

    const renderPayslips = () => {
      const run = getSelectedRun();
      const query = document.querySelector('#payslip-search').value.trim().toLocaleLowerCase();
      const visibleEmployees = run.employees.filter((employee) =>
        !query || `${employee.name} ${employee.employeeNo}`.toLocaleLowerCase().includes(query)
      );
      payslipBody.innerHTML = visibleEmployees.map((employee) => `<tr>
        <td><span class="payroll-person-copy"><strong>${escapeHtml(employee.name)}</strong><small>${escapeHtml(employee.employeeNo)}</small></span></td>
        <td class="payroll-numeric">${hoursFormat.format(employee.hours)}</td>
        <td class="payroll-numeric">${moneyFormat.format(employee.grossPay)}</td>
        <td class="payroll-numeric payroll-emphasis">${moneyFormat.format(employee.netPay)}</td>
        <td><span class="review-status review-status-approved"><span></span>Approved</span></td>
        <td><button class="review-open-button" type="button" data-open-payslip="${escapeHtml(employee.employeeNo)}">Generate</button></td>
      </tr>`).join('');
      document.querySelector('#payslip-empty-state').hidden = visibleEmployees.length > 0;
      document.querySelector('#payslip-visible-count').textContent = String(visibleEmployees.length);
      document.querySelector('#payslip-total-count').textContent = String(run.employees.length);
    };

    const renderRegister = () => {
      const run = getSelectedRun();
      const totals = getTotals(run.employees);
      document.querySelector('#register-run-id').textContent = run.id;
      document.querySelector('#register-period').textContent = run.period;
      document.querySelector('#register-row-count').textContent =
        `${run.employees.length} employee${run.employees.length === 1 ? '' : 's'} · ${hoursFormat.format(totals.hours)} hours`;
      registerBody.innerHTML = run.employees.map((employee) => `<tr>
        <td><span class="payroll-person-copy"><strong>${escapeHtml(employee.name)}</strong><small>${escapeHtml(employee.employeeNo)}</small></span></td>
        <td class="payroll-numeric">${hoursFormat.format(employee.hours)}</td>
        <td class="payroll-numeric">${moneyFormat.format(employee.rate)}</td>
        <td class="payroll-numeric payroll-emphasis">${moneyFormat.format(employee.grossPay)}</td>
        <td class="payroll-numeric">${moneyFormat.format(employee.sss)}</td>
        <td class="payroll-numeric">${moneyFormat.format(employee.philhealth)}</td>
        <td class="payroll-numeric">${moneyFormat.format(employee.pagibig)}</td>
        <td class="payroll-numeric">${moneyFormat.format(employee.tax)}</td>
        <td class="payroll-numeric">${moneyFormat.format(employee.deductions)}</td>
        <td class="payroll-numeric payroll-emphasis">${moneyFormat.format(employee.netPay)}</td>
      </tr>`).join('');
      registerFooter.innerHTML = `<tr>
        <th scope="row">TOTAL</th>
        <td class="payroll-numeric">${hoursFormat.format(totals.hours)}</td>
        <td>—</td>
        <td class="payroll-numeric">${moneyFormat.format(totals.grossPay)}</td>
        <td class="payroll-numeric">${moneyFormat.format(totals.sss)}</td>
        <td class="payroll-numeric">${moneyFormat.format(totals.philhealth)}</td>
        <td class="payroll-numeric">${moneyFormat.format(totals.pagibig)}</td>
        <td class="payroll-numeric">${moneyFormat.format(totals.tax)}</td>
        <td class="payroll-numeric">${moneyFormat.format(totals.deductions)}</td>
        <td class="payroll-numeric">${moneyFormat.format(totals.netPay)}</td>
      </tr>`;
    };

    const renderRun = () => {
      const run = getSelectedRun();
      const totals = getTotals(run.employees);
      document.querySelector('#payslip-employee-count').textContent = String(run.employees.length);
      document.querySelector('#payslip-gross-total').textContent = moneyFormat.format(totals.grossPay);
      document.querySelector('#payslip-deduction-total').textContent = moneyFormat.format(totals.deductions);
      document.querySelector('#payslip-net-total').textContent = moneyFormat.format(totals.netPay);
      renderPayslips();
      renderRegister();
    };

    const openPayslip = (run, employee) => {
      document.querySelector('#payslip-dialog-title').textContent = 'Employee payslip';
      document.querySelector('#payslip-period-label').textContent = run.period;
      document.querySelector('#payslip-run-reference').textContent = `${run.id} · Approved`;
      document.querySelector('#payslip-employee-name').textContent = employee.name;
      document.querySelector('#payslip-employee-number').textContent = employee.employeeNo;
      document.querySelector('#payslip-hourly-rate').textContent = moneyFormat.format(employee.rate);
      document.querySelector('#payslip-hours').textContent = hoursFormat.format(employee.hours);
      document.querySelector('#payslip-gross').textContent = moneyFormat.format(employee.grossPay);
      document.querySelector('#payslip-sss').textContent = moneyFormat.format(employee.sss);
      document.querySelector('#payslip-philhealth').textContent = moneyFormat.format(employee.philhealth);
      document.querySelector('#payslip-pagibig').textContent = moneyFormat.format(employee.pagibig);
      document.querySelector('#payslip-tax').textContent = moneyFormat.format(employee.tax);
      document.querySelector('#payslip-total-deductions').textContent = moneyFormat.format(employee.deductions);
      document.querySelector('#payslip-net').textContent = moneyFormat.format(employee.netPay);
      dialog.showModal();
    };

    const csvCell = (value) => `"${String(value).replace(/"/g, '""')}"`;
    const downloadRegister = () => {
      const run = getSelectedRun();
      const rows = [
        ['Run ID', 'Pay period', 'Status', 'Employee ID', 'Employee', 'Hours', 'Hourly rate', 'Gross pay', 'SSS', 'PhilHealth', 'Pag-IBIG', 'Tax', 'Total deductions', 'Net pay'],
        ...run.employees.map((employee) => [
          run.id,
          run.period,
          run.status,
          employee.employeeNo,
          employee.name,
          employee.hours.toFixed(2),
          employee.rate.toFixed(2),
          employee.grossPay.toFixed(2),
          employee.sss.toFixed(2),
          employee.philhealth.toFixed(2),
          employee.pagibig.toFixed(2),
          employee.tax.toFixed(2),
          employee.deductions.toFixed(2),
          employee.netPay.toFixed(2),
        ]),
      ];
      const csv = `\uFEFF${rows.map((row) => row.map(csvCell).join(',')).join('\r\n')}`;
      const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' }));
      const download = document.createElement('a');
      download.href = url;
      download.download = `payroll-register-${run.id.toLocaleLowerCase()}.csv`;
      document.body.append(download);
      download.click();
      download.remove();
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
      showToast('Downloaded the fictional payroll register CSV.');
    };

    runSelect.innerHTML = approvedRuns.map((run) =>
      `<option value="${escapeHtml(run.id)}">${escapeHtml(run.period)} · ${escapeHtml(run.id)}</option>`
    ).join('');
    runSelect.value = approvedRuns[0].id;

    const tabs = [...document.querySelectorAll('[data-payroll-record-tab]')];
    const setActiveTab = (name) => {
      tabs.forEach((tab) => {
        const isSelected = tab.dataset.payrollRecordTab === name;
        tab.setAttribute('aria-selected', String(isSelected));
        tab.tabIndex = isSelected ? 0 : -1;
        document.querySelector(`#${tab.getAttribute('aria-controls')}`).hidden = !isSelected;
      });
    };
    tabs.forEach((tab, index) => {
      tab.addEventListener('click', () => setActiveTab(tab.dataset.payrollRecordTab));
      tab.addEventListener('keydown', (event) => {
        if (!['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(event.key)) return;
        event.preventDefault();
        const nextIndex = event.key === 'Home' ? 0
          : event.key === 'End' ? tabs.length - 1
            : (index + (event.key === 'ArrowRight' ? 1 : tabs.length - 1)) % tabs.length;
        tabs[nextIndex].focus();
        setActiveTab(tabs[nextIndex].dataset.payrollRecordTab);
      });
    });

    runSelect.addEventListener('change', renderRun);
    document.querySelector('#payslip-search').addEventListener('input', renderPayslips);
    document.querySelector('[data-clear-payslip-search]').addEventListener('click', () => {
      const search = document.querySelector('#payslip-search');
      search.value = '';
      renderPayslips();
      search.focus();
    });
    payslipBody.addEventListener('click', (event) => {
      const button = event.target.closest('[data-open-payslip]');
      if (!button) return;
      const run = getSelectedRun();
      const employee = run.employees.find((item) => item.employeeNo === button.dataset.openPayslip);
      if (employee) openPayslip(run, employee);
    });
    document.querySelectorAll('[data-close-payslip]').forEach((button) => {
      button.addEventListener('click', () => dialog.close());
    });
    dialog.addEventListener('click', (event) => {
      if (event.target === dialog) dialog.close();
    });
    document.querySelector('[data-print-payslip]').addEventListener('click', () => window.print());
    document.querySelector('#register-export-button').addEventListener('click', downloadRegister);

    renderRun();
  }

  function initializeReportsWorkspace() {
    const reportBody = document.querySelector('#report-table-body');
    const auditBody = document.querySelector('#audit-log-body');
    const pipelineList = document.querySelector('#pipeline-stages');
    if (!reportBody || !auditBody || !pipelineList) return;

    const makeEmployee = (employeeNo, name, hours, rate, grossPay, sss, philhealth, pagibig, tax) => {
      const deductions = sss + philhealth + pagibig + tax;
      return {
        employeeNo,
        name,
        hours,
        rate,
        grossPay,
        sss,
        philhealth,
        pagibig,
        tax,
        deductions,
        netPay: grossPay - deductions,
      };
    };
    const runs = [
      {
        id: 'PR-2026-010',
        period: 'Nov 1–15, 2026',
        status: 'Approved',
        employees: [
          makeEmployee('PSU-PT-001', 'Alyssa Mendoza', 12, 110, 1320, 59.4, 26.4, 100, 0),
          makeEmployee('PSU-PT-002', 'Benjamin Cruz', 10, 125, 1250, 56.25, 25, 100, 0),
          makeEmployee('PSU-PT-003', 'Camille Reyes', 8, 105, 840, 37.8, 16.8, 100, 0),
        ],
      },
      {
        id: 'PR-2026-008',
        period: 'Oct 1–15, 2026',
        status: 'Approved',
        employees: [
          makeEmployee('PSU-PT-001', 'Alyssa Mendoza', 6, 110, 660, 29.7, 13.2, 100, 0),
          makeEmployee('PSU-PT-004', 'Daniel Flores', 5, 115, 575, 25.88, 11.5, 100, 0),
        ],
      },
    ];
    const moneyFormat = new Intl.NumberFormat('en-PH', {
      style: 'currency',
      currency: 'PHP',
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    });
    const hoursFormat = new Intl.NumberFormat('en-PH', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    const escapeHtml = (value) => String(value).replace(/[&<>"']/g, (character) => ({
      '&': '&amp;',
      '<': '&lt;',
      '>': '&gt;',
      '"': '&quot;',
      "'": '&#39;',
    })[character]);
    const csvCell = (value) => `"${String(value).replace(/"/g, '""')}"`;
    const roundMoney = (value) => Math.round((value + Number.EPSILON) * 100) / 100;
    const getTotals = (employees) => employees.reduce((totals, employee) => ({
      hours: totals.hours + employee.hours,
      grossPay: roundMoney(totals.grossPay + employee.grossPay),
      sss: roundMoney(totals.sss + employee.sss),
      philhealth: roundMoney(totals.philhealth + employee.philhealth),
      pagibig: roundMoney(totals.pagibig + employee.pagibig),
      tax: roundMoney(totals.tax + employee.tax),
      deductions: roundMoney(totals.deductions + employee.deductions),
      netPay: roundMoney(totals.netPay + employee.netPay),
    }), {
      hours: 0,
      grossPay: 0,
      sss: 0,
      philhealth: 0,
      pagibig: 0,
      tax: 0,
      deductions: 0,
      netPay: 0,
    });

    let auditEntries = [
      { id: 'LOG-006', timestamp: 'Dec 7, 2026 · 9:42 AM', category: 'Reports', actor: 'Maria Clara', action: 'Viewed payroll summary', entity: 'Nov 1–15, 2026', result: 'Completed', details: 'Opened the fictional payroll summary report.' },
      { id: 'LOG-005', timestamp: 'Nov 15, 2026 · 3:10 PM', category: 'Approval', actor: 'Jose Ramos', action: 'Approved payroll run', entity: 'PR-2026-010', result: 'Approved', details: 'Recorded an approval in the sample review queue.' },
      { id: 'LOG-004', timestamp: 'Nov 15, 2026 · 2:54 PM', category: 'Payslips', actor: 'Maria Clara', action: 'Generated sample payslip', entity: 'PSU-PT-002', result: 'Preview only', details: 'Viewed an individual fictional pay statement.' },
      { id: 'LOG-003', timestamp: 'Nov 15, 2026 · 2:48 PM', category: 'Reports', actor: 'Maria Clara', action: 'Exported payroll register', entity: 'PR-2026-010', result: 'Downloaded', details: 'Downloaded a fictional payroll register CSV.' },
      { id: 'LOG-002', timestamp: 'Nov 15, 2026 · 2:36 PM', category: 'Payroll', actor: 'Maria Clara', action: 'Calculated payroll preview', entity: 'PR-2026-010', result: 'Preview only', details: 'Viewed a local payroll calculation; no run was saved.' },
      { id: 'LOG-001', timestamp: 'Oct 31, 2026 · 11:16 AM', category: 'Pipeline', actor: 'System demo', action: 'Completed sample pipeline check', entity: 'PR-2026-008', result: 'Completed', details: 'Checked the seeded approved run without saving changes.' },
    ];
    let nextAuditNumber = auditEntries.length + 1;
    const reportType = document.querySelector('#report-type-filter');
    const reportPeriod = document.querySelector('#report-period-filter');
    const reportSearch = document.querySelector('#report-search');
    const auditSearch = document.querySelector('#audit-search');
    const auditCategory = document.querySelector('#audit-category-filter');
    const auditEmpty = document.querySelector('#audit-empty-state');
    const reportEmpty = document.querySelector('#report-empty-state');
    const auditTimestampFormat = new Intl.DateTimeFormat('en-PH', {
      dateStyle: 'medium',
      timeStyle: 'short',
    });
    const getFilteredRuns = () => runs.filter((run) =>
      run.status === 'Approved' && (reportPeriod.value === 'all' || run.id === reportPeriod.value)
    );
    const recordAudit = (category, action, entity, result, details) => {
      auditEntries.unshift({
        id: `LOG-${String(nextAuditNumber).padStart(3, '0')}`,
        timestamp: auditTimestampFormat.format(new Date()),
        category,
        actor: category === 'Pipeline' ? 'System demo' : 'Maria Clara',
        action,
        entity,
        result,
        details,
      });
      nextAuditNumber += 1;
      renderAudit();
    };

    const reportDefinitions = {
      summary: {
        description: 'Payroll totals by period',
        headings: ['PAY PERIOD', 'RUN', 'EMPLOYEES', 'HOURS', 'GROSS PAY', 'DEDUCTIONS', 'NET PAY'],
        getRows: (filteredRuns) => filteredRuns.map((run) => {
          const totals = getTotals(run.employees);
          return {
            values: [run.period, run.id, String(run.employees.length), hoursFormat.format(totals.hours), moneyFormat.format(totals.grossPay), moneyFormat.format(totals.deductions), moneyFormat.format(totals.netPay)],
            searchText: `${run.period} ${run.id}`,
          };
        }),
        numericStart: 2,
      },
      earnings: {
        description: 'Employee earnings by approved period',
        headings: ['PAY PERIOD', 'EMPLOYEE ID', 'EMPLOYEE', 'HOURS', 'HOURLY RATE', 'GROSS PAY', 'DEDUCTIONS', 'NET PAY'],
        getRows: (filteredRuns) => filteredRuns.flatMap((run) => run.employees.map((employee) => ({
          values: [run.period, employee.employeeNo, employee.name, hoursFormat.format(employee.hours), moneyFormat.format(employee.rate), moneyFormat.format(employee.grossPay), moneyFormat.format(employee.deductions), moneyFormat.format(employee.netPay)],
          searchText: `${run.period} ${run.id} ${employee.employeeNo} ${employee.name}`,
        }))),
        numericStart: 3,
      },
      deductions: {
        description: 'Contribution and tax totals by period',
        headings: ['PAY PERIOD', 'RUN', 'EMPLOYEES', 'SSS', 'PHILHEALTH', 'PAG-IBIG', 'TAX', 'TOTAL DEDUCTIONS'],
        getRows: (filteredRuns) => filteredRuns.map((run) => {
          const totals = getTotals(run.employees);
          return {
            values: [run.period, run.id, String(run.employees.length), moneyFormat.format(totals.sss), moneyFormat.format(totals.philhealth), moneyFormat.format(totals.pagibig), moneyFormat.format(totals.tax), moneyFormat.format(totals.deductions)],
            searchText: `${run.period} ${run.id}`,
          };
        }),
        numericStart: 2,
      },
    };

    const buildReportOutput = () => {
      const definition = reportDefinitions[reportType.value];
      const filteredRuns = getFilteredRuns();
      const query = reportSearch.value.trim().toLocaleLowerCase();
      const rows = definition.getRows(filteredRuns).filter((row) =>
        !query || row.searchText.toLocaleLowerCase().includes(query) ||
        row.values.some((value) => value.toLocaleLowerCase().includes(query))
      );
      return { definition, filteredRuns, rows };
    };

    const renderReportChart = (filteredRuns) => {
      const chart = document.querySelector('#payroll-report-chart');
      const chartRuns = filteredRuns.map((run) => ({ run, totals: getTotals(run.employees) }));
      const maxGross = Math.max(...chartRuns.map(({ totals }) => totals.grossPay), 1);
      chart.innerHTML = chartRuns.map(({ run, totals }) => {
        const grossWidth = Math.max(2, totals.grossPay / maxGross * 100);
        const netWidth = Math.max(2, totals.netPay / maxGross * 100);
        return `<div class="report-chart-row">
          <span class="report-chart-period">${escapeHtml(run.period)}</span>
          <div class="report-chart-bars" aria-label="Gross ${moneyFormat.format(totals.grossPay)}, net ${moneyFormat.format(totals.netPay)}">
            <div class="report-chart-track"><span class="report-chart-bar report-chart-gross" style="width:${grossWidth}%"></span></div>
            <div class="report-chart-track"><span class="report-chart-bar report-chart-net" style="width:${netWidth}%"></span></div>
          </div>
          <span class="report-chart-total">${moneyFormat.format(totals.grossPay)}<small>gross · ${moneyFormat.format(totals.netPay)} net</small></span>
        </div>`;
      }).join('');
      chart.hidden = chartRuns.length === 0;
    };

    const renderReport = () => {
      const { definition, filteredRuns, rows } = buildReportOutput();
      const totals = getTotals(filteredRuns.flatMap((run) => run.employees));
      document.querySelector('#report-period-count').textContent = String(filteredRuns.length);
      document.querySelector('#report-employee-count').textContent = String(
        filteredRuns.reduce((count, run) => count + run.employees.length, 0)
      );
      document.querySelector('#report-gross-total').textContent = moneyFormat.format(totals.grossPay);
      document.querySelector('#report-net-total').textContent = moneyFormat.format(totals.netPay);
      document.querySelector('#report-deduction-note').textContent = `Total sample deductions: ${moneyFormat.format(totals.deductions)}`;
      document.querySelector('#report-results-description').textContent = definition.description;
      document.querySelector('#report-row-count').textContent = String(rows.length);
      document.querySelector('#report-table-head').innerHTML = `<tr>${definition.headings.map((heading) => `<th>${escapeHtml(heading)}</th>`).join('')}</tr>`;
      reportBody.innerHTML = rows.map((row) => `<tr>${row.values.map((value, index) =>
        `<td${index >= definition.numericStart ? ' class="report-numeric"' : ''}>${escapeHtml(value)}</td>`
      ).join('')}</tr>`).join('');
      reportEmpty.hidden = rows.length > 0;
      renderReportChart(filteredRuns);
    };

    const getVisibleAuditEntries = () => {
      const query = auditSearch.value.trim().toLocaleLowerCase();
      return auditEntries.filter((entry) => {
        const categoryMatches = !auditCategory.value || entry.category === auditCategory.value;
        const queryMatches = !query ||
          [entry.id, entry.timestamp, entry.category, entry.actor, entry.action, entry.entity, entry.result, entry.details]
            .some((value) => value.toLocaleLowerCase().includes(query));
        return categoryMatches && queryMatches;
      });
    };

    const renderAudit = () => {
      if (!auditBody) return;
      const entries = getVisibleAuditEntries();
      auditBody.innerHTML = entries.map((entry) => `<tr>
        <td><span class="audit-event-id">${escapeHtml(entry.id)}</span></td>
        <td>${escapeHtml(entry.timestamp)}</td>
        <td><span class="audit-category audit-category-${entry.category.toLocaleLowerCase()}">${escapeHtml(entry.category)}</span></td>
        <td>${escapeHtml(entry.actor)}</td>
        <td><strong>${escapeHtml(entry.action)}</strong><small>${escapeHtml(entry.details)}</small></td>
        <td>${escapeHtml(entry.entity)}</td>
        <td><span class="audit-result">${escapeHtml(entry.result)}</span></td>
      </tr>`).join('');
      auditEmpty.hidden = entries.length > 0;
      document.querySelector('#audit-visible-count').textContent = String(entries.length);
      document.querySelector('#audit-total-count').textContent = String(auditEntries.length);
    };

    const downloadCsv = (filename, headings, rows, message) => {
      const csv = `\uFEFF${[headings, ...rows].map((row) => row.map(csvCell).join(',')).join('\r\n')}`;
      const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' }));
      const download = document.createElement('a');
      download.href = url;
      download.download = filename;
      document.body.append(download);
      download.click();
      download.remove();
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
      showToast(message);
    };

    document.querySelector('#report-type-filter').addEventListener('change', renderReport);
    document.querySelector('#report-period-filter').addEventListener('change', renderReport);
    document.querySelector('#report-search').addEventListener('input', renderReport);
    document.querySelector('#report-export-button').addEventListener('click', () => {
      const { definition, filteredRuns, rows } = buildReportOutput();
      const reportName = reportType.options[reportType.selectedIndex].text;
      downloadCsv(
        `payroll-${reportType.value}-${reportPeriod.value.toLocaleLowerCase()}.csv`,
        definition.headings,
        rows.map((row) => row.values),
        'Downloaded the filtered sample payroll report.'
      );
      recordAudit('Reports', 'Exported payroll report', reportName, 'Downloaded', `${rows.length} rows from ${filteredRuns.length} sample period(s).`);
    });

    document.querySelector('#audit-search').addEventListener('input', renderAudit);
    document.querySelector('#audit-category-filter').addEventListener('change', renderAudit);
    document.querySelector('[data-clear-audit-filters]').addEventListener('click', () => {
      auditSearch.value = '';
      auditCategory.value = '';
      renderAudit();
      auditSearch.focus();
    });
    document.querySelector('#audit-export-button').addEventListener('click', () => {
      const entries = getVisibleAuditEntries();
      const headings = ['Event ID', 'Timestamp', 'Category', 'Actor', 'Action', 'Entity', 'Result', 'Details'];
      const rows = entries.map((entry) => [
        entry.id,
        entry.timestamp,
        entry.category,
        entry.actor,
        entry.action,
        entry.entity,
        entry.result,
        entry.details,
      ]);
      downloadCsv('payroll-audit-log-demo.csv', headings, rows, 'Downloaded the filtered sample audit log.');
      recordAudit('Reports', 'Exported audit log', 'Filtered audit events', 'Downloaded', `${entries.length} sample event(s) exported.`);
    });

    const pipelineRun = runs.find((run) => run.id === 'PR-2026-010');
    const pipelineTotals = getTotals(pipelineRun.employees);
    const pipelineStages = [
      {
        title: 'Approved payroll source',
        description: 'Confirm the approved sample run and its employee lines are present.',
        check: () => pipelineRun.status === 'Approved' && pipelineRun.employees.length === 3 &&
          pipelineRun.employees.every((employee) => employee.employeeNo && employee.hours > 0),
      },
      {
        title: 'Payroll totals',
        description: 'Check the prepared sample gross pay, deductions, and net pay totals.',
        check: () => pipelineTotals.grossPay === 3410 && pipelineTotals.deductions === 521.65 &&
          pipelineTotals.netPay === 2888.35 && pipelineRun.employees.every((employee) =>
            roundMoney(employee.grossPay - employee.deductions) === employee.netPay
          ),
      },
      {
        title: 'Review and approval',
        description: 'Confirm the run is already marked Approved in this isolated sample.',
        check: () => pipelineRun.status === 'Approved',
      },
      {
        title: 'Payslip and register preview',
        description: 'Confirm every employee line can be represented in the sample output.',
        check: () => pipelineRun.employees.length > 0 &&
          new Set(pipelineRun.employees.map((employee) => employee.employeeNo)).size === pipelineRun.employees.length,
      },
      {
        title: 'Reports and audit trail',
        description: 'Confirm period totals are available for the sample reports.',
        check: () => runs.some((run) => run.id === pipelineRun.id && run.employees.length > 0) &&
          Number.isFinite(pipelineTotals.grossPay + pipelineTotals.deductions + pipelineTotals.netPay),
      },
    ];
    pipelineStages.forEach((stage) => { stage.status = 'Ready'; });

    const renderPipeline = () => {
      pipelineList.innerHTML = pipelineStages.map((stage, index) => `<li class="pipeline-stage pipeline-stage-${stage.status.toLocaleLowerCase()}">
        <span class="pipeline-stage-number" aria-hidden="true">${stage.status === 'Passed' ? '✓' : String(index + 1).padStart(2, '0')}</span>
        <span class="pipeline-stage-copy"><strong>${escapeHtml(stage.title)}</strong><small>${escapeHtml(stage.description)}</small></span>
        <span class="pipeline-stage-status">${escapeHtml(stage.status)}</span>
      </li>`).join('');
      const statuses = pipelineStages.map((stage) => stage.status);
      const badge = document.querySelector('#pipeline-ready-badge');
      badge.textContent = statuses.includes('Running') ? 'Validation running'
        : statuses.includes('Failed') ? 'Needs attention'
          : statuses.every((status) => status === 'Passed') ? 'Validation passed' : 'Sample ready';
      badge.className = `pipeline-ready-badge ${statuses.includes('Failed') ? 'pipeline-badge-failed' : statuses.every((status) => status === 'Passed') ? 'pipeline-badge-passed' : ''}`;
    };

    const setActiveTab = (name) => {
      document.querySelectorAll('[data-report-tab]').forEach((tab) => {
        const isSelected = tab.dataset.reportTab === name;
        tab.setAttribute('aria-selected', String(isSelected));
        tab.tabIndex = isSelected ? 0 : -1;
        document.querySelector(`#${tab.getAttribute('aria-controls')}`).hidden = !isSelected;
      });
    };
    const tabNames = ['reports', 'audit-logs', 'pipeline'];
    const hashTab = window.location.hash.slice(1);
    setActiveTab(tabNames.includes(hashTab) ? hashTab : 'reports');
    document.querySelectorAll('[data-report-tab]').forEach((tab, index, tabs) => {
      tab.addEventListener('click', () => {
        const name = tab.dataset.reportTab;
        setActiveTab(name);
        window.location.hash = name;
      });
      tab.addEventListener('keydown', (event) => {
        if (!['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(event.key)) return;
        event.preventDefault();
        const nextIndex = event.key === 'Home' ? 0
          : event.key === 'End' ? tabs.length - 1
            : (index + (event.key === 'ArrowRight' ? 1 : tabs.length - 1)) % tabs.length;
        tabs[nextIndex].focus();
        setActiveTab(tabs[nextIndex].dataset.reportTab);
        window.location.hash = tabs[nextIndex].dataset.reportTab;
      });
    });
    window.addEventListener('hashchange', () => {
      const name = window.location.hash.slice(1);
      if (tabNames.includes(name)) setActiveTab(name);
    });

    document.querySelector('#pipeline-validate-button').addEventListener('click', async (event) => {
      const button = event.currentTarget;
      const feedback = document.querySelector('#pipeline-feedback');
      button.disabled = true;
      button.textContent = 'Validating sample…';
      pipelineStages.forEach((stage) => { stage.status = 'Queued'; });
      feedback.textContent = 'Checking the approved fixture. No payroll data will be changed.';
      renderPipeline();

      for (let index = 0; index < pipelineStages.length; index += 1) {
        const stage = pipelineStages[index];
        stage.status = 'Running';
        renderPipeline();
        await new Promise((resolve) => window.setTimeout(resolve, 220));
        const passed = stage.check();
        stage.status = passed ? 'Passed' : 'Failed';
        renderPipeline();
        recordAudit('Pipeline', passed ? 'Pipeline stage passed' : 'Pipeline stage failed', `${pipelineRun.id} · ${stage.title}`, passed ? 'Passed' : 'Failed', stage.description);
        if (!passed) {
          pipelineStages.slice(index + 1).forEach((nextStage) => { nextStage.status = 'Blocked'; });
          renderPipeline();
          feedback.textContent = `Validation stopped at "${stage.title}". Review the sample run data before trying again.`;
          button.disabled = false;
          button.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m5 12 4 4L19 6"/><circle cx="12" cy="12" r="9"/></svg> Validate sample pipeline';
          showToast('Sample pipeline validation stopped because a check failed.');
          return;
        }
      }

      feedback.textContent = 'All five sample checks passed. No records, approvals, or payments were changed.';
      recordAudit('Pipeline', 'Validated sample pipeline', pipelineRun.id, 'Completed', 'All five local fixture checks passed; no records were saved.');
      button.disabled = false;
      button.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m5 12 4 4L19 6"/><circle cx="12" cy="12" r="9"/></svg> Run validation again';
      showToast('All five fictional payroll pipeline checks passed.');
    });

    renderReport();
    renderAudit();
    renderPipeline();
  }

  function showToast(message) {
    const region = document.querySelector('#toast-region');
    if (!region) return;
    const toast = document.createElement('div');
    toast.className = 'toast';
    toast.setAttribute('role', 'status');
    toast.textContent = message;
    region.append(toast);
    window.setTimeout(() => toast.remove(), 3500);
  }

  function initializeEmployeePortal() {
    const periodSelect = document.querySelector('#portal-period-select');
    const recordsBody = document.querySelector('#portal-records-body');
    const payslipsBody = document.querySelector('#portal-payslips-body');
    const correctionDialog = document.querySelector('#portal-correction-dialog');
    const payslipDialog = document.querySelector('#payslip-dialog');
    if (!periodSelect || !recordsBody || !payslipsBody || !correctionDialog || !payslipDialog) return;

    const moneyFormat = new Intl.NumberFormat('en-PH', {
      style: 'currency',
      currency: 'PHP',
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    });
    const hoursFormat = new Intl.NumberFormat('en-PH', {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    });
    const employee = {
      employeeNo: 'PSU-PT-001',
      name: 'Alyssa Mendoza',
      email: 'alyssa.mendoza@example.test',
      department: 'Library Services',
      position: 'Library Assistant',
      rate: 110,
    };
    const runs = [
      {
        id: 'PR-2026-010',
        period: 'Nov 1–15, 2026',
        status: 'Approved',
        hours: 12,
        grossPay: 1320,
        sss: 59.4,
        philhealth: 26.4,
        pagibig: 100,
        tax: 0,
        netPay: 1134.2,
        timeRecords: [
          { date: 'Nov 2, 2026', shift: '8:30 AM – 12:30 PM', hours: 4 },
          { date: 'Nov 6, 2026', shift: '8:30 AM – 12:30 PM', hours: 4 },
          { date: 'Nov 12, 2026', shift: '8:30 AM – 12:30 PM', hours: 4 },
        ],
      },
      {
        id: 'PR-2026-008',
        period: 'Oct 1–15, 2026',
        status: 'Approved',
        hours: 6,
        grossPay: 660,
        sss: 29.7,
        philhealth: 13.2,
        pagibig: 100,
        tax: 0,
        netPay: 517.1,
        timeRecords: [
          { date: 'Oct 2, 2026', shift: '8:30 AM – 11:30 AM', hours: 3 },
          { date: 'Oct 9, 2026', shift: '8:30 AM – 11:30 AM', hours: 3 },
        ],
      },
    ];
    const escapeHtml = (value) => String(value).replace(/[&<>"']/g, (character) => ({
      '&': '&amp;',
      '<': '&lt;',
      '>': '&gt;',
      '"': '&quot;',
      "'": '&#39;',
    })[character]);
    const getSelectedRun = () => runs.find((run) => run.id === periodSelect.value);
    const getActiveTab = () => {
      const tab = window.location.hash.slice(1);
      return ['overview', 'time-records', 'payslips', 'profile'].includes(tab) ? tab : 'overview';
    };
    const setActiveTab = (name, updateUrl) => {
      document.querySelectorAll('[data-portal-tab]').forEach((tab) => {
        const selected = tab.dataset.portalTab === name;
        tab.classList.toggle('active', selected);
        if (tab.matches('[role="tab"]')) {
          tab.setAttribute('aria-selected', String(selected));
          tab.tabIndex = selected ? 0 : -1;
        } else if (selected) {
          tab.setAttribute('aria-current', 'page');
        } else {
          tab.removeAttribute('aria-current');
        }
      });
      document.querySelectorAll('[data-portal-panel]').forEach((panel) => {
        panel.hidden = panel.dataset.portalPanel !== name;
      });
      if (updateUrl) window.history.replaceState(null, '', `#${name}`);
    };

    const renderCorrectionRequests = () => {
      const requestList = document.querySelector('#portal-correction-list');
      const emptyState = document.querySelector('#portal-correction-empty');
      emptyState.hidden = correctionRequests.length > 0;
      requestList.innerHTML = correctionRequests.map((request) => `<article class="portal-request-item">
        <div><strong>${escapeHtml(request.date)} · ${escapeHtml(request.id)}</strong><p>${escapeHtml(request.reason)}</p></div>
        <span>${escapeHtml(request.status)}</span>
      </article>`).join('');
      document.querySelector('#portal-correction-count').textContent = String(correctionRequests.length);
    };

    const renderTimeRecords = (run) => {
      const rows = run.timeRecords.map((record) => `<tr>
        <td>${escapeHtml(record.date)}</td>
        <td>${escapeHtml(record.shift)}</td>
        <td class="portal-numeric">${hoursFormat.format(record.hours)}</td>
        <td><span class="portal-record-status">Approved</span></td>
        <td><button class="portal-text-button" type="button" data-portal-correction-date="${escapeHtml(record.date)}">Request correction</button></td>
      </tr>`).join('');
      recordsBody.innerHTML = rows;
      document.querySelector('#portal-overview-records').innerHTML = run.timeRecords.slice(0, 3).map((record) => `<tr>
        <td>${escapeHtml(record.date)}</td>
        <td class="portal-numeric">${hoursFormat.format(record.hours)}</td>
        <td><span class="portal-record-status">Approved</span></td>
      </tr>`).join('');
      document.querySelector('#portal-record-count').textContent = String(run.timeRecords.length);
      document.querySelector('#portal-record-hours').textContent = `${hoursFormat.format(run.hours)} hours`;
      document.querySelector('#portal-record-period').textContent = run.period;
      document.querySelector('#portal-record-count-copy').textContent = String(run.timeRecords.length);
      document.querySelector('#portal-record-count-footer').textContent = String(run.timeRecords.length);
      document.querySelector('#portal-payslip-period').textContent = run.period;
    };

    const renderRun = () => {
      const run = getSelectedRun();
      if (!run) {
        showToast('Select one of the available sample pay periods.');
        return;
      }
      document.querySelector('#portal-current-period').textContent = run.period;
      document.querySelector('#portal-hours-total').textContent = hoursFormat.format(run.hours);
      document.querySelector('#portal-gross-total').textContent = moneyFormat.format(run.grossPay);
      document.querySelector('#portal-deductions-total').textContent = moneyFormat.format(run.grossPay - run.netPay);
      document.querySelector('#portal-net-total').textContent = moneyFormat.format(run.netPay);
      document.querySelector('#portal-latest-run').textContent = run.id;
      document.querySelector('#portal-latest-period').textContent = run.period;
      document.querySelector('#portal-latest-net').textContent = moneyFormat.format(run.netPay);
      document.querySelector('#portal-payslip-count').textContent = '1';
      document.querySelector('#portal-payslips-body').innerHTML = `<tr>
        <td><span class="payroll-person-copy"><strong>${escapeHtml(run.period)}</strong><small>${escapeHtml(run.id)}</small></span></td>
        <td class="portal-numeric">${hoursFormat.format(run.hours)}</td>
        <td class="portal-numeric">${moneyFormat.format(run.grossPay)}</td>
        <td class="portal-numeric portal-pay-emphasis">${moneyFormat.format(run.netPay)}</td>
        <td><span class="portal-record-status">Approved sample</span></td>
        <td><button class="button button-outline button-small" type="button" data-open-portal-payslip>View statement</button></td>
      </tr>`;
      renderTimeRecords(run);
    };

    const openPayslip = () => {
      const run = getSelectedRun();
      if (!run) {
        showToast('Select a sample pay period before opening a statement.');
        return;
      }
      document.querySelector('#payslip-dialog-title').textContent = 'Employee payslip';
      document.querySelector('#payslip-period-label').textContent = run.period;
      document.querySelector('#payslip-run-reference').textContent = `${run.id} · Approved sample`;
      document.querySelector('#payslip-employee-name').textContent = employee.name;
      document.querySelector('#payslip-employee-number').textContent = employee.employeeNo;
      document.querySelector('#payslip-hourly-rate').textContent = moneyFormat.format(employee.rate);
      document.querySelector('#payslip-hours').textContent = hoursFormat.format(run.hours);
      document.querySelector('#payslip-gross').textContent = moneyFormat.format(run.grossPay);
      document.querySelector('#payslip-sss').textContent = moneyFormat.format(run.sss);
      document.querySelector('#payslip-philhealth').textContent = moneyFormat.format(run.philhealth);
      document.querySelector('#payslip-pagibig').textContent = moneyFormat.format(run.pagibig);
      document.querySelector('#payslip-tax').textContent = moneyFormat.format(run.tax);
      document.querySelector('#payslip-total-deductions').textContent = moneyFormat.format(run.grossPay - run.netPay);
      document.querySelector('#payslip-net').textContent = moneyFormat.format(run.netPay);
      payslipDialog.showModal();
    };

    periodSelect.innerHTML = runs.map((run) =>
      `<option value="${escapeHtml(run.id)}">${escapeHtml(run.period)} · ${escapeHtml(run.id)}</option>`
    ).join('');
    periodSelect.value = runs[0].id;

    const correctionRequests = [];
    const correctionForm = document.querySelector('#portal-correction-form');
    const correctionReason = document.querySelector('#portal-correction-reason');
    let nextCorrectionId = 1;

    document.querySelectorAll('[data-portal-tab]').forEach((tab) => {
      tab.addEventListener('click', (event) => {
        if (tab.matches('a')) event.preventDefault();
        setActiveTab(tab.dataset.portalTab, true);
      });
    });
    const contentTabs = [...document.querySelectorAll('[data-portal-tab][role="tab"]')];
    contentTabs.forEach((tab, index) => {
      tab.addEventListener('keydown', (event) => {
        if (!['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(event.key)) return;
        event.preventDefault();
        const nextIndex = event.key === 'Home' ? 0
          : event.key === 'End' ? contentTabs.length - 1
            : (index + (event.key === 'ArrowRight' ? 1 : contentTabs.length - 1)) % contentTabs.length;
        contentTabs[nextIndex].focus();
        setActiveTab(contentTabs[nextIndex].dataset.portalTab, true);
      });
    });
    document.querySelectorAll('[data-portal-goto-tab]').forEach((button) => {
      button.addEventListener('click', () => setActiveTab(button.dataset.portalGotoTab, true));
    });
    periodSelect.addEventListener('change', renderRun);
    recordsBody.addEventListener('click', (event) => {
      const button = event.target.closest('[data-portal-correction-date]');
      if (!button) return;
      document.querySelector('#portal-correction-date').value = button.dataset.portalCorrectionDate;
      correctionReason.value = '';
      correctionReason.setCustomValidity('');
      correctionDialog.showModal();
      correctionReason.focus();
    });
    correctionForm.addEventListener('submit', (event) => {
      event.preventDefault();
      if (!correctionForm.reportValidity()) return;
      const reason = correctionReason.value.trim();
      if (reason.length < 10) {
        correctionReason.setCustomValidity('Please provide at least 10 characters so staff can understand the request.');
        correctionReason.reportValidity();
        return;
      }
      correctionReason.setCustomValidity('');
      correctionRequests.unshift({
        id: `DEMO-${String(nextCorrectionId).padStart(3, '0')}`,
        date: document.querySelector('#portal-correction-date').value,
        reason,
        status: 'Pending · demo only',
      });
      nextCorrectionId += 1;
      renderCorrectionRequests();
      correctionDialog.close();
      correctionForm.reset();
      showToast('Correction request recorded in this demo only; it was not sent to payroll staff.');
    });
    correctionReason.addEventListener('input', () => correctionReason.setCustomValidity(''));
    document.querySelectorAll('[data-close-portal-correction]').forEach((button) => {
      button.addEventListener('click', () => correctionDialog.close());
    });
    correctionDialog.addEventListener('click', (event) => {
      if (event.target === correctionDialog) correctionDialog.close();
    });
    payslipsBody.addEventListener('click', (event) => {
      if (event.target.closest('[data-open-portal-payslip]')) openPayslip();
    });
    document.querySelectorAll('[data-open-portal-payslip]').forEach((button) => {
      button.addEventListener('click', openPayslip);
    });
    document.querySelectorAll('[data-close-portal-payslip]').forEach((button) => {
      button.addEventListener('click', () => payslipDialog.close());
    });
    payslipDialog.addEventListener('click', (event) => {
      if (event.target === payslipDialog) payslipDialog.close();
    });
    document.querySelector('[data-print-portal-payslip]').addEventListener('click', () => window.print());
    document.querySelector('[data-profile-update]').addEventListener('click', () => {
      showToast('Profile updates are not enabled in this frontend demo. Contact the Payroll Office for changes.');
    });

    renderRun();
    renderCorrectionRequests();
    setActiveTab(getActiveTab(), false);
  }
})();
