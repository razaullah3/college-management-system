document.querySelectorAll('main input:not([type=checkbox]):not([type=hidden]):not([type=submit]),main select,main textarea').forEach(e => e.classList.add(e.tagName === 'SELECT' ? 'form-select' : 'form-control'));
const side = document.getElementById('side');
if (side) {
  document.getElementById('burger').onclick = () => side.classList.toggle('open');
  side.querySelectorAll('a').forEach(a => { if (a.getAttribute('href') === location.pathname) a.classList.add('on'); });
}
document.querySelectorAll('[data-print]').forEach(b => b.onclick = () => window.print());
document.querySelectorAll('form[data-confirm]').forEach(f => f.onsubmit = () => confirm(f.dataset.confirm));
document.querySelectorAll('[data-all]').forEach(b => b.onclick = () => document.querySelectorAll('input[name=present]').forEach(c => c.checked = b.dataset.all === '1'));
