// public/js/theme-switcher.js
document.addEventListener('DOMContentLoaded', () => {
    const buttons = document.querySelectorAll('button[data-bs-theme-value]');
    if (!buttons.length) return;
  
    // Kaydedilen temayı al ve butonları güncelle
    const saved = localStorage.getItem('site-theme') || document.documentElement.getAttribute('data-bs-theme') || 'dark';
    buttons.forEach(btn => {
      btn.classList.toggle('active', btn.dataset.bsThemeValue === saved);
    });
  
    // Tema değiştirme olayını ekle
    buttons.forEach(btn => {
      btn.addEventListener('click', () => {
        const theme = btn.dataset.bsThemeValue;
        document.documentElement.setAttribute('data-bs-theme', theme);
        localStorage.setItem('site-theme', theme);
        buttons.forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
      });
    });
  });