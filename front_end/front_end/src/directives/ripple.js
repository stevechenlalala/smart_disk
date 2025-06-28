// src/directives/ripple.js
export default {
  mounted(el) {
    el.style.position = 'relative';
    el.style.overflow = 'hidden';

    el.addEventListener('click', function (e) {
      const rect = el.getBoundingClientRect();
      const ripple = document.createElement('span');

      const size = Math.max(rect.width, rect.height);
      ripple.style.width = ripple.style.height = `${size}px`;
      ripple.style.position = 'absolute';
      ripple.style.borderRadius = '50%';
      ripple.style.background = 'rgba(255, 255, 255, 0.5)';
      ripple.style.left = `${e.clientX - rect.left - size / 2}px`;
      ripple.style.top = `${e.clientY - rect.top - size / 2}px`;
      ripple.style.transform = 'scale(0)';
      ripple.style.transition = 'transform 0.5s, opacity 0.8s';
      ripple.style.pointerEvents = 'none';
      ripple.classList.add('vue-ripple');

      el.appendChild(ripple);

      requestAnimationFrame(() => {
        ripple.style.transform = 'scale(2)';
        ripple.style.opacity = '0';
      });

      setTimeout(() => ripple.remove(), 800);
    });
  }
};