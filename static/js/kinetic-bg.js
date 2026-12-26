(function () {
  const canvas = document.getElementById('kinetic-bg');
  if (!canvas) return;

  const ctx = canvas.getContext('2d');
  if (!ctx) return;

  const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  let width = 0;
  let height = 0;
  let dpr = 1;
  let rafId = null;
  let isPaused = document.hidden;

  const pointer = { x: 0.5, y: 0.35, targetX: 0.5, targetY: 0.35, active: false };
  let scrollY = window.scrollY || 0;
  let particles = [];

  function buildParticles() {
    const isMobile = width < 768;
    const count = isMobile ? 16 : 34;
    particles = Array.from({ length: count }, (_, i) => ({
      x: Math.random() * width,
      y: Math.random() * height,
      vx: (Math.random() - 0.5) * (isMobile ? 0.18 : 0.32),
      vy: (Math.random() - 0.5) * (isMobile ? 0.18 : 0.32),
      r: 1.1 + (i % 3) * 0.65,
      depth: 0.25 + (i % 4) * 0.22,
      alpha: 0.12 + (i % 5) * 0.04,
    }));
  }

  function resize() {
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    width = window.innerWidth;
    height = window.innerHeight;
    canvas.width = Math.floor(width * dpr);
    canvas.height = Math.floor(height * dpr);
    canvas.style.width = width + 'px';
    canvas.style.height = height + 'px';
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    buildParticles();
  }

  function drawFrame() {
    ctx.clearRect(0, 0, width, height);

    // Smooth cursor lighting follow
    pointer.x += (pointer.targetX - pointer.x) * 0.06;
    pointer.y += (pointer.targetY - pointer.y) * 0.06;

    const glowX = pointer.x * width;
    const glowY = pointer.y * height;
    const glowRadius = Math.max(width, height) * (width < 768 ? 0.42 : 0.36);

    const grad = ctx.createRadialGradient(glowX, glowY, 0, glowX, glowY, glowRadius);
    grad.addColorStop(0, 'rgba(204, 255, 0, 0.075)');
    grad.addColorStop(0.45, 'rgba(204, 255, 0, 0.02)');
    grad.addColorStop(1, 'rgba(7, 8, 10, 0)');
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, width, height);

    // Subtle parallax kinetic particles
    const parallaxOffset = scrollY * 0.08;
    for (let i = 0; i < particles.length; i++) {
      const p = particles[i];
      if (!prefersReducedMotion) {
        p.x += p.vx;
        p.y += p.vy;
        if (p.x < -20) p.x = width + 20;
        if (p.x > width + 20) p.x = -20;
        if (p.y < -20) p.y = height + 20;
        if (p.y > height + 20) p.y = -20;
      }

      const py = ((p.y - parallaxOffset * p.depth) % height + height) % height;
      const px = p.x + (pointer.x - 0.5) * 18 * p.depth;

      ctx.beginPath();
      ctx.arc(px, py, p.r, 0, Math.PI * 2);
      ctx.fillStyle = `rgba(204, 255, 0, ${p.alpha})`;
      ctx.fill();
    }
  }

  function loop() {
    if (isPaused || prefersReducedMotion) return;
    drawFrame();
    rafId = requestAnimationFrame(loop);
  }

  window.addEventListener('resize', resize, { passive: true });
  window.addEventListener('scroll', () => {
    scrollY = window.scrollY || 0;
  }, { passive: true });

  window.addEventListener('pointermove', (e) => {
    if (width === 0 || height === 0) return;
    pointer.targetX = e.clientX / width;
    pointer.targetY = e.clientY / height;
  }, { passive: true });

  document.addEventListener('visibilitychange', () => {
    isPaused = document.hidden;
    if (isPaused && rafId) {
      cancelAnimationFrame(rafId);
      rafId = null;
    } else if (!isPaused && !prefersReducedMotion && !rafId) {
      loop();
    }
  });

  resize();
  drawFrame();
  if (!prefersReducedMotion && !isPaused) {
    loop();
  }
})();
