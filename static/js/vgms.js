/* VGMS — Frontend logic */

// ── Horloge en temps réel ────────────────────────────────────────────────────
(function () {
  const el = document.getElementById('horloge');
  if (!el) return;
  function tick() {
    el.textContent = new Date().toLocaleTimeString('fr-FR', { hour12: false });
  }
  tick();
  setInterval(tick, 1000);
})();


// ── Graphique en barres (bar chart) ─────────────────────────────────────────
function renderBarChart(containerId, data, labelKey, valueKey) {
  const container = document.getElementById(containerId);
  if (!container || !data?.length) return;

  const max = Math.max(...data.map(d => d[valueKey]), 1);

  container.innerHTML = data.map(d => {
    const heightPct = Math.max((d[valueKey] / max) * 100, 2);
    const isEmpty = d[valueKey] === 0;
    return `
      <div class="bar-chart__col" title="${d[labelKey]}: ${d[valueKey]} détection${d[valueKey] !== 1 ? 's' : ''}">
        <div class="bar-chart__bar" style="height:${heightPct}%; opacity:${isEmpty ? .2 : 1};"></div>
        <span class="bar-chart__label">${d[labelKey]}</span>
      </div>
    `;
  }).join('');
}


// ── Modals ───────────────────────────────────────────────────────────────────
function openModal(id) {
  const el = document.getElementById(id);
  if (el) el.classList.add('is-open');
}

function closeModal(id) {
  const el = document.getElementById(id);
  if (el) el.classList.remove('is-open');
}

function closeOnOverlay(evt, id) {
  if (evt.target === evt.currentTarget) closeModal(id);
}

document.addEventListener('keydown', function (e) {
  if (e.key === 'Escape') {
    document.querySelectorAll('.modal-overlay.is-open').forEach(m => {
      m.classList.remove('is-open');
    });
  }
});

// Ouvrir les modals si des erreurs Django sont présentes
document.addEventListener('DOMContentLoaded', function () {
  const formErrors = document.querySelectorAll('.form-error');
  if (formErrors.length > 0) {
    // Logique optionnelle à étendre
  }
});


// ── Modal édition caméra ─────────────────────────────────────────────────────
function openEditModal(pk, nom, emplacement, ip, flux, resolution, fps, statut, notes) {
  document.getElementById('edit_nom').value        = nom;
  document.getElementById('edit_emplacement').value = emplacement;
  document.getElementById('edit_ip').value         = ip;
  document.getElementById('edit_flux').value       = flux;
  document.getElementById('edit_fps').value        = fps;
  document.getElementById('edit_notes').value      = notes;

  const resSelect = document.getElementById('edit_resolution');
  if (resSelect) {
    for (let opt of resSelect.options) {
      opt.selected = opt.value === resolution;
    }
  }

  const statSelect = document.getElementById('edit_statut');
  if (statSelect) {
    for (let opt of statSelect.options) {
      opt.selected = opt.value === statut;
    }
  }

  const form = document.getElementById('editForm');
  if (form) {
    form.action = `/cameras/${pk}/modifier/`;
  }

  openModal('modalEdit');
}


// ── Toggle caméra on/off (AJAX) ───────────────────────────────────────────────
async function toggleCamera(pk, btn) {
  const csrf = document.cookie.match(/csrftoken=([^;]+)/)?.[1] ?? '';
  try {
    const res = await fetch(`/cameras/${pk}/toggle/`, {
      method: 'POST',
      headers: { 'X-CSRFToken': csrf, 'Content-Type': 'application/json' },
    });
    if (!res.ok) throw new Error('Réponse serveur invalide');
    const data = await res.json();

    const badge = btn.closest('.cam-card')?.querySelector('.status-badge');
    if (badge) {
      badge.className = `status-badge status-badge--${data.statut.toLowerCase()}`;
      badge.querySelector('.status-badge__dot').className = 'status-badge__dot';
      badge.childNodes[badge.childNodes.length - 1].nodeValue = ` ${
        data.statut === 'ACTIF' ? 'Actif' : data.statut === 'INACTIF' ? 'Inactif' : 'Erreur'
      }`;
    }

    const isOn = data.statut === 'ACTIF';
    btn.classList.toggle('icon-btn--on', isOn);
    btn.title = isOn ? 'Désactiver' : 'Activer';

    const card = btn.closest('.cam-card');
    if (card) {
      card.classList.toggle('cam-card--actif', isOn);
    }

  } catch (err) {
    console.error('Erreur toggle caméra:', err);
    alert('Impossible de changer l\'état de la caméra.');
  }
}


// ── Marquer alerte comme lue (AJAX) ──────────────────────────────────────────
document.addEventListener('click', async function (e) {
  const btn = e.target.closest('.mark-read-btn[data-id]');
  if (!btn) return;

  // On laisse le form submit standard dans ce projet,
  // mais on peut facilement basculer en AJAX ici
});


// ── Auto-refresh des stats dans la topbar ────────────────────────────────────
(function () {
  const topbarVal = document.querySelector('.topbar-stat__val');
  if (!topbarVal) return;

  setInterval(async function () {
    try {
      const res = await fetch('/api/stats/');
      if (!res.ok) return;
      const data = await res.json();
      topbarVal.textContent = data.total ?? topbarVal.textContent;

      // Mettre à jour le badge alertes
      const alertBadge = document.querySelector('.topbar-alert-badge');
      if (data.alertes_non_lues > 0) {
        if (alertBadge) {
          alertBadge.lastChild.textContent = ' ' + data.alertes_non_lues;
        }
      }
    } catch (_) { /* silencieux */ }
  }, 30_000);
})();


// ── Toast auto-dismiss ───────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', function () {
  document.querySelectorAll('.toast').forEach(toast => {
    setTimeout(() => {
      toast.style.transition = 'opacity .4s';
      toast.style.opacity = '0';
      setTimeout(() => toast.remove(), 400);
    }, 4000);
  });
});
