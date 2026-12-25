import { store, catIcon, frequentEntries } from '../store.js';
import { html, icon, monthName, short } from '../format.js';

export const monthHead = (buttons = html`<button type="button" class="btn main on-tabs" data-action="add-transaction">${icon('plus')}Ghi giao dịch</button>`, title = '') => html`
  <div class="head"><div class="month">
    <button type="button" class="btn square no-print" data-action="month" data-delta="-1" aria-label="Tháng trước">${icon('left')}</button>
    <h1>${title && `${title} `}${title ? monthName(store.month).toLowerCase() : monthName(store.month)}</h1>
    <button type="button" class="btn square no-print" data-action="month" data-delta="1" aria-label="Tháng sau">${icon('right')}</button>
    ${store.month !== store.state.today.slice(0, 7) && html`<button type="button" class="link no-print" data-action="this-month">Về tháng này</button>`}</div>
    <div class="no-print">${buttons}</div></div>`;

const chips = list => list.length > 0 && html`<div class="chips"><span class="soft">Hay ghi:</span>${list.map(p => html`<button type="button" data-action="repeat-entry" data-id="${p.key}" title="Ghi ngay cho hôm nay">${icon(catIcon(p.category))}${p.description} <b>${short(p.amount)}</b></button>`)}</div>`;

export const quickBox = () => html`<div class="no-print quick-area"><form class="quick" data-submit="quick">
  <input name="text" maxlength="120" autocomplete="off" aria-label="Ghi nhanh, ví dụ: cơm trưa 35k" placeholder="Ví dụ: cơm trưa 35k"><button class="btn">Ghi</button></form>${chips(frequentEntries())}</div>`;

export const notices = (s, limit = 99) => s.notices.length > 0 && html`<ul class="notices">${s.notices.slice(0, limit).map(n => html`<li class="${{ over: 'bad', near: 'near' }[n.level] || ''}">${icon('warning')}<span>${n.text}</span></li>`)}${s.notices.length > limit && html`<li><a href="#/ngan-sach">Xem thêm ${s.notices.length - limit} lưu ý</a></li>`}</ul>`;

export const barClass = b => b.spent > b.limit ? 'bad' : b.spent >= b.limit * .8 ? 'near' : '';
