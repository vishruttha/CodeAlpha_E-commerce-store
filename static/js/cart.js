(function () {
  const inFlight = new Set();

  function getCookie(name) {
    const match = document.cookie.match(new RegExp('(?:^|; )' + name + '=([^;]*)'));
    return match ? decodeURIComponent(match[1]) : '';
  }

  function showToast(message, type = 'info') {
    const container = document.getElementById('toast-container');
    if (!container) return;
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.setAttribute('role', 'status');
    toast.textContent = message;
    container.appendChild(toast);
    requestAnimationFrame(() => toast.classList.add('is-visible'));
    setTimeout(() => {
      toast.classList.remove('is-visible');
      setTimeout(() => toast.remove(), 250);
    }, 3200);
  }

  function updateBadge(count) {
    const badge = document.getElementById('cart-count-badge');
    if (!badge) return;
    badge.textContent = count;
    badge.classList.remove('bump');
    void badge.offsetWidth;
    badge.classList.add('bump');
  }

  function escapeHtml(str) {
    return String(str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  function renderDrawer(cart) {
    const body = document.getElementById('cart-drawer-body');
    const footer = document.getElementById('cart-drawer-footer');
    if (!body || !footer) return;

    updateBadge(cart.item_count);

    if (cart.is_empty) {
      body.innerHTML = '<p class="muted">Your cart is empty. Start adding gear!</p>';
      footer.innerHTML = '<a href="/products/" class="btn btn-primary btn-block">Browse Catalog</a>';
      return;
    }

    body.innerHTML = cart.items
      .map(
        (item) => `
      <div class="drawer-item ${item.issue ? 'has-issue' : ''}" data-item-id="${item.id}">
        ${item.image_url ? `<img src="${escapeHtml(item.image_url)}" alt="${escapeHtml(item.product_name)}" class="drawer-item-img">` : ''}
        <div class="drawer-item-meta">
          <a href="/products/${escapeHtml(item.product_slug)}/" class="drawer-item-name">${escapeHtml(item.product_name)}</a>
          <div class="muted">${escapeHtml(item.variant_label)} · ${escapeHtml(item.unit_price_formatted)}</div>
          ${item.issue ? `<div class="field-error">${escapeHtml(item.issue)}</div>` : ''}
          ${
            item.issue_type === 'price_changed'
              ? `<button type="button" class="btn btn-secondary btn-sm" data-drawer-ack="${item.id}">Accept Price</button>`
              : ''
          }
          <div class="drawer-item-actions">
            <button type="button" class="btn btn-secondary btn-sm" data-drawer-qty="-1" data-item-id="${item.id}" aria-label="Decrease">−</button>
            <span>${item.quantity}</span>
            <button type="button" class="btn btn-secondary btn-sm" data-drawer-qty="1" data-item-id="${item.id}" ${item.quantity >= item.max_stock ? 'disabled' : ''} aria-label="Increase">+</button>
            <button type="button" class="btn btn-danger btn-sm" data-drawer-remove="${item.id}">Remove</button>
          </div>
        </div>
        <div class="drawer-item-total">${escapeHtml(item.line_total_formatted)}</div>
      </div>`
      )
      .join('');

    footer.innerHTML = `
      <div class="summary-row"><span>Subtotal</span><span>${escapeHtml(cart.subtotal_formatted)}</span></div>
      <div class="summary-row"><span>Delivery</span><span>${escapeHtml(cart.delivery_charge_formatted)}</span></div>
      <div class="summary-row summary-total"><span>Total</span><strong>${escapeHtml(cart.total_formatted)}</strong></div>
      ${
        cart.has_issues
          ? '<p class="field-error">Resolve item issues above before checkout.</p><button type="button" class="btn btn-secondary btn-block" disabled>Checkout Blocked</button>'
          : '<a href="/orders/checkout/" class="btn btn-primary btn-block">Checkout</a>'
      }
      <a href="/cart/" class="btn btn-secondary btn-block">View Full Cart</a>
    `;
  }

  function openDrawer() {
    const drawer = document.getElementById('cart-drawer');
    const backdrop = document.getElementById('cart-drawer-backdrop');
    if (!drawer || !backdrop) return;
    drawer.classList.add('is-open');
    drawer.setAttribute('aria-hidden', 'false');
    backdrop.classList.add('is-open');
  }

  function closeDrawer() {
    const drawer = document.getElementById('cart-drawer');
    const backdrop = document.getElementById('cart-drawer-backdrop');
    if (!drawer || !backdrop) return;
    drawer.classList.remove('is-open');
    drawer.setAttribute('aria-hidden', 'true');
    backdrop.classList.remove('is-open');
  }

  async function apiPost(url, payload, lockKey) {
    if (inFlight.has(lockKey)) return null;
    inFlight.add(lockKey);
    try {
      const resp = await fetch(url, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': getCookie('csrftoken'),
        },
        body: JSON.stringify(payload),
      });
      const data = await resp.json().catch(() => ({}));
      if (!resp.ok || !data.ok) {
        showToast(data.error || 'Could not update cart. Please try again.', 'error');
        if (data.cart) renderDrawer(data.cart);
        return null;
      }
      if (data.cart) renderDrawer(data.cart);
      return data;
    } catch (err) {
      showToast('Network error. Check your connection and try again.', 'error');
      return null;
    } finally {
      inFlight.delete(lockKey);
    }
  }

  async function refreshCartDrawer() {
    try {
      const resp = await fetch('/cart/api/');
      const data = await resp.json();
      if (data.ok && data.cart) renderDrawer(data.cart);
    } catch (_) {
      // Ignore silent background refresh error
    }
  }

  document.addEventListener('click', async (e) => {
    const addBtn = e.target.closest('[data-add-to-cart]');
    if (addBtn) {
      const variantId = addBtn.dataset.variantId;
      if (!variantId) return;
      const qtyInputId = addBtn.dataset.qtyInput;
      const qty = qtyInputId ? Number(document.getElementById(qtyInputId)?.value || 1) : 1;

      addBtn.disabled = true;
      const origText = addBtn.textContent;
      addBtn.textContent = 'Adding...';
      const res = await apiPost('/cart/api/add/', { variant_id: variantId, quantity: qty }, `add-${variantId}`);
      addBtn.disabled = false;
      addBtn.textContent = origText;

      if (res) {
        showToast('Added to cart!', 'success');
        openDrawer();
      }
      return;
    }

    if (e.target.closest('#open-cart-drawer')) {
      await refreshCartDrawer();
      openDrawer();
      return;
    }
    if (e.target.closest('#close-cart-drawer') || e.target.id === 'cart-drawer-backdrop') {
      closeDrawer();
      return;
    }

    const drawerQtyBtn = e.target.closest('[data-drawer-qty]');
    if (drawerQtyBtn) {
      const itemId = drawerQtyBtn.dataset.itemId;
      const delta = Number(drawerQtyBtn.dataset.drawerQty);
      const row = drawerQtyBtn.closest('.drawer-item');
      const currentQty = Number(row?.querySelector('.drawer-item-actions span')?.textContent || 1);
      await apiPost('/cart/api/update/', { item_id: itemId, quantity: currentQty + delta }, `upd-${itemId}`);
      return;
    }

    const drawerRemoveBtn = e.target.closest('[data-drawer-remove]');
    if (drawerRemoveBtn) {
      const itemId = drawerRemoveBtn.dataset.drawerRemove;
      await apiPost('/cart/api/remove/', { item_id: itemId }, `rem-${itemId}`);
      return;
    }

    const drawerAckBtn = e.target.closest('[data-drawer-ack]');
    if (drawerAckBtn) {
      const itemId = drawerAckBtn.dataset.drawerAck;
      await apiPost('/cart/api/acknowledge-price/', { item_id: itemId }, `ack-${itemId}`);
      return;
    }

    // Full cart page controls
    const pageQtyBtn = e.target.closest('[data-cart-qty-delta]');
    if (pageQtyBtn) {
      const itemId = pageQtyBtn.dataset.itemId;
      const delta = Number(pageQtyBtn.dataset.cartQtyDelta);
      const row = pageQtyBtn.closest('.cart-item-row');
      const currentQty = Number(row?.querySelector('.cart-qty-val')?.textContent || 1);
      const res = await apiPost('/cart/api/update/', { item_id: itemId, quantity: currentQty + delta }, `upd-${itemId}`);
      if (res) window.location.reload();
      return;
    }

    const pageRemoveBtn = e.target.closest('[data-cart-remove]');
    if (pageRemoveBtn) {
      const itemId = pageRemoveBtn.dataset.cartRemove;
      const res = await apiPost('/cart/api/remove/', { item_id: itemId }, `rem-${itemId}`);
      if (res) window.location.reload();
      return;
    }

    const pageAckBtn = e.target.closest('[data-cart-ack-price]');
    if (pageAckBtn) {
      const itemId = pageAckBtn.dataset.cartAckPrice;
      const res = await apiPost('/cart/api/acknowledge-price/', { item_id: itemId }, `ack-${itemId}`);
      if (res) window.location.reload();
    }
  });

  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') closeDrawer();
  });
})();
