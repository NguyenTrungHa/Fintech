import { api } from './api.js';

const $ = selector => document.querySelector(selector);

function show() {
  const register = location.hash === '#dang-ky';
  $('#login').hidden = register;
  $('#register').hidden = !register;
}

async function submit(form, task) {
  const error = form.querySelector('.error'), buttons = document.querySelectorAll('.auth-form button');
  error.hidden = true;
  buttons.forEach(b => { b.disabled = true; });
  try {
    await task();
    location.replace('index.html');
  } catch (e) {
    error.textContent = e.message;
    error.hidden = false;
    buttons.forEach(b => { b.disabled = false; });
  }
}

addEventListener('hashchange', show);
show();

$('#login-form').onsubmit = event => {
  event.preventDefault();
  submit(event.target, () => api('POST', '/auth/login', Object.fromEntries(new FormData(event.target))));
};
$('#demo').onclick = () => submit($('#login-form'), () => api('POST', '/auth/login', { username: 'demo', password: 'Demo123!' }));
$('#register-form').onsubmit = event => {
  event.preventDefault();
  submit(event.target, () => {
    const { again, consent, ...data } = Object.fromEntries(new FormData(event.target));
    if (again !== data.password) throw new Error('Hai lần nhập mật khẩu không giống nhau.');
    return api('POST', '/auth/register', { ...data, consent: consent === 'on' });
  });
};

api('GET', '/auth/me').then(() => location.replace('index.html'), () => {});
