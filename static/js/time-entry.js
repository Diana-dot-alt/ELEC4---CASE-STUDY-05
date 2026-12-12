/* psu-fixes-v1: manual time record entry */
(() => {
  const pill = document.querySelector('.time-period-pill');
  if (!pill || !window.payrollApi) return;
  const api = window.payrollApi.apiFetch;
  const esc = (v) => String(v).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);

  const button = document.createElement('button');
  button.type = 'button';
  button.className = 'button button-primary button-small';
  button.textContent = 'Add time record';
  pill.insertAdjacentElement('beforebegin', button);

  const dialog = document.createElement('dialog');
  dialog.className = 'employee-dialog';
  dialog.innerHTML = `
    <form class="employee-dialog-form" id="time-entry-form">
      <div class="dialog-heading">
        <div><span class="eyebrow">TIME RECORD</span><h2>Add time record</h2><p>Manual entry for one shift (24-hour time).</p></div>
        <button class="icon-button dialog-close" type="button" aria-label="Close dialog" data-close>×</button>
      </div>
      <label class="form-field">Employee<select name="employee_id" required></select></label>
      <div class="employee-form-grid">
        <label class="form-field">Work date<input name="work_date" type="date" required></label>
        <label class="form-field">Break (minutes)<input name="break_minutes" type="number" min="0" step="1" value="60" required></label>
        <label class="form-field">Time in<input name="time_in" type="time" value="08:00" required></label>
        <label class="form-field">Time out<input name="time_out" type="time" value="17:00" required></label>
      </div>
      <p class="time-entry-error" role="alert" hidden></p>
      <div class="dialog-actions">
        <button class="button button-outline" type="button" data-close>Cancel</button>
        <button class="button button-primary" type="submit">Save record</button>
      </div>
    </form>`;
  document.body.appendChild(dialog);

  const form = dialog.querySelector('form');
  const error = dialog.querySelector('.time-entry-error');
  dialog.querySelectorAll('[data-close]').forEach((b) => b.addEventListener('click', () => dialog.close()));

  button.addEventListener('click', async () => {
    error.hidden = true;
    try {
      const data = await api('/api/employees');
      const active = (data.employees || []).filter((e) => e.status === 'Active');
      form.employee_id.innerHTML = active.length
        ? active.map((e) => `<option value="${e.id}">${esc(e.name)} (${esc(e.number)})</option>`).join('')
        : '<option value="">No active employees</option>';
    } catch (err) {
      error.textContent = err.message;
      error.hidden = false;
    }
    form.work_date.value = new Date().toISOString().slice(0, 10);
    dialog.showModal();
  });

  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    if (!form.reportValidity()) return;
    error.hidden = true;
    try {
      await api('/api/time-records', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          employee_id: Number(form.employee_id.value),
          work_date: form.work_date.value,
          time_in: form.time_in.value,
          time_out: form.time_out.value,
          break_minutes: Number(form.break_minutes.value),
        }),
      });
      dialog.close();
      window.location.reload();
    } catch (err) {
      error.textContent = err.message;
      error.hidden = false;
    }
  });
})();
