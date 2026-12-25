/* Thông báo và hộp thoại dùng chung. */
import { html, icon, money, groupTyped, readAmount, isPlainAmount } from './format.js';

const $ = selector => document.querySelector(selector);
let timer;

export function toast(message, action) {
  const box = $('#toast');
  box.innerHTML = html`<span>${message}</span>${action && html`<button type="button">${action.label}</button>`}`;
  if (action) box.querySelector('button').onclick = () => { box.hidden = true; action.run(); };
  box.hidden = false;
  clearTimeout(timer);
  timer = setTimeout(() => { box.hidden = true; }, action ? 7000 : 3500);
}

export const closeDialog = () => $('#dialog').close();

export function openDialog(title, body, wide = false) {
  const dialog = $('#dialog');
  dialog.className = wide ? 'wide' : '';
  dialog.innerHTML = html`<div class="dialog-head"><h2 id="dialog-title">${title}</h2>
    <button type="button" aria-label="Đóng" data-close>${icon('close')}</button></div>${body}`;
  dialog.setAttribute('aria-labelledby', 'dialog-title');
  if (!dialog.open) dialog.showModal();
  dialog.querySelectorAll('[data-close]').forEach(b => { b.onclick = closeDialog; });
  return dialog;
}

const options = (list, value) => list.map(([v, label]) => html`<option value="${v}" ${v === value ? 'selected' : ''}>${label}</option>`);

/* Chọn bằng một lần bấm thay vì mở danh sách thả xuống. */
export const tiles = (name, list, value) => list.map(([v, label, picture]) => html`<label><input type="radio" name="${name}" value="${v}" ${v === value ? 'checked' : ''}><span>${icon(picture)}${label}</span></label>`);

function field(f) {
  if (Array.isArray(f)) return html`<div class="pair">${f.map(field)}</div>`;
  if (f.more) return html`<details class="more" ${f.open ? 'open' : ''}><summary>${f.more} <span class="in">Đổi</span></summary>${f.fields.map(field)}</details>`;
  const id = 'f-' + f.name;
  const hint = f.hint && html`<small>${f.hint}</small>`;
  if (f.type === 'switch') {
    return html`<div class="switch" role="radiogroup" aria-label="${f.label}">${f.options.map(([v, label]) =>
      html`<label><input type="radio" name="${f.name}" value="${v}" ${v === f.value ? 'checked' : ''}>${label}</label>`)}</div>`;
  }
  if (f.type === 'tiles') {
    const value = f.options.some(([v]) => v === f.value) ? f.value : f.options[0][0];
    return html`<fieldset class="field"><legend>${f.label}</legend><div class="tiles" data-tiles="${f.name}">${tiles(f.name, f.options, value)}</div></fieldset>`;
  }
  let input;
  if (f.type === 'select') input = html`<select id="${id}" name="${f.name}">${options(f.options, f.value)}</select>`;
  else if (f.type === 'money') input = html`<input id="${id}" name="${f.name}" data-money inputmode="${f.negative ? 'text' : 'numeric'}" autocomplete="off" value="${f.value || f.value === 0 ? groupTyped(String(f.value)) : ''}" ${f.optional ? '' : 'required'}>`;
  else input = html`<input id="${id}" name="${f.name}" type="${f.type || 'text'}" value="${f.value ?? ''}" maxlength="${f.max || 80}" ${f.optional ? '' : 'required'} autocomplete="${f.autocomplete || 'off'}" ${f.list && html`list="${id}-list"`}>${f.list && html`<datalist id="${id}-list">${f.list.map(v => html`<option value="${v}"></option>`)}</datalist>`}`;
  const keys = f.keys && html`<div class="amount-keys">${[['000', '000'], ['+', 'Cộng'], ['-', 'Trừ'], ['k', 'Nghìn']].map(([k, label]) => html`<button type="button" data-key="${k}" data-for="${id}" aria-label="${label}">${k}</button>`)}</div>`;
  return html`<div class="field"><label for="${id}">${f.label}</label>${input}${f.type === 'money' && html`<small class="sum" aria-live="polite" hidden></small>`}${keys}${hint}</div>`;
}

/* fields: mảng mô tả ô nhập; một mảng con gồm 2 ô sẽ nằm cùng hàng. submit nhận dữ liệu đã đọc, ném lỗi thì hiện ngay trong form. */
export function formDialog({ title, fields, submit, label = 'Lưu', remove, intro, danger }) {
  const dialog = openDialog(title, html`<form>${intro && html`<p class="note" style="margin-bottom:14px">${intro}</p>`}
    ${fields.map(field)}
    <p class="error" role="alert" hidden></p>
    <div class="buttons">${remove && html`<button type="button" class="link danger" data-remove>${remove.label || 'Xóa'}</button>`}
      <button type="button" class="btn" data-close>Hủy</button><button class="btn ${danger ? 'danger' : 'main'}">${label}</button></div></form>`);
  dialog.querySelectorAll('[data-close]').forEach(b => { b.onclick = closeDialog; });
  const form = dialog.querySelector('form');
  form.addEventListener('invalid', e => { const box = e.target.closest('details'); if (box) box.open = true; }, true);   // ô sai nằm trong phần đang gập
  const run = async (button, task) => {
    const error = form.querySelector('.error');
    error.hidden = true; button.disabled = true;
    try { await task(); }
    catch (e) { error.textContent = e.message; error.hidden = false; }
    finally { button.disabled = false; }
  };
  form.onsubmit = event => {
    event.preventDefault();
    const values = Object.fromEntries(new FormData(form));
    form.querySelectorAll('[data-money]').forEach(i => { values[i.name] = i.value.trim() ? readAmount(i.value) : 0; });
    run(event.submitter || form.querySelector('.btn.main'), () => {
      if (Object.values(values).some(Number.isNaN)) throw new Error('Không hiểu số tiền. Ví dụ hợp lệ: 35000, 35k, 1tr5, 20k+15k.');
      return submit(values);
    });
  };
  if (remove) form.querySelector('[data-remove]').onclick = event => run(event.target, remove.run);
  const first = form.querySelector('.field input:not([type=radio]), .field select');
  first?.focus();
  return form;
}

export function confirmDialog(title, text, label, run) {
  formDialog({ title, intro: text, fields: [], label, danger: true, submit: run });
}

/* Ô tiền: số thường thì tự thêm dấu chấm hàng nghìn; có phép tính hoặc "k", "tr" thì hiện kết quả bên dưới. */
document.addEventListener('input', event => {
  const input = event.target;
  if (!input.matches?.('[data-money]')) return;
  const plain = isPlainAmount(input.value), sum = input.parentElement.querySelector('.sum');
  if (plain) input.value = groupTyped(input.value);
  if (!sum) return;
  const value = plain ? 0 : readAmount(input.value);
  sum.hidden = plain || Number.isNaN(value);
  if (!sum.hidden) sum.textContent = `= ${money(value)}`;
});
document.addEventListener('focusout', event => {
  const input = event.target;
  if (!input.matches?.('[data-money]') || isPlainAmount(input.value)) return;
  const value = readAmount(input.value);
  if (Number.isNaN(value)) return;
  input.value = groupTyped(String(value));
  const sum = input.parentElement.querySelector('.sum');
  if (sum) sum.hidden = true;
});
/* Phím phụ cho bàn phím số của điện thoại. Giữ con trỏ trong ô khi bấm. */
document.addEventListener('pointerdown', event => { if (event.target.closest?.('[data-key]')) event.preventDefault(); });
document.addEventListener('click', event => {
  const key = event.target.closest?.('[data-key]');
  if (!key) return;
  const input = document.getElementById(key.dataset.for);
  input.focus();
  input.value = (isPlainAmount(input.value) && key.dataset.key !== '000' ? input.value.replace(/\./g, '') : input.value) + key.dataset.key;
  input.dispatchEvent(new Event('input', { bubbles: true }));
});
