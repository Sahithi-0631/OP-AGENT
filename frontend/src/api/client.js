const API_BASE = import.meta.env.VITE_API_BASE || '';

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: {
      'Content-Type': 'application/json',
      ...(options.headers || {}),
    },
    ...options,
  });
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const err = await res.json();
      detail = err.detail || detail;
    } catch {
      // ignore
    }
    throw new Error(detail);
  }
  return res.json();
}

export const api = {
  health: () => request('/api/health'),
  getCities: () => request('/api/cities'),
  resolveLocation: (latitude, longitude) =>
    request('/api/location/resolve', {
      method: 'POST',
      body: JSON.stringify({ latitude, longitude }),
    }),
  getDoctors: (filters = {}) => {
    const params = new URLSearchParams();
    Object.entries(filters).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') params.set(k, String(v));
    });
    return request(`/api/doctors?${params.toString()}`);
  },
  chatAgent: (payload) =>
    request('/api/chat', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  getBookings: () => request('/api/bookings?include_cancelled=false'),
  cancelBooking: (bookingId) =>
    request(`/api/bookings/${bookingId}/cancel`, { method: 'PATCH' }),
  getNotifications: () => request('/api/notifications'),
  markNotificationRead: (id) =>
    request(`/api/notifications/${id}/read`, { method: 'PATCH' }),
  updateReceptionStatus: (payload) =>
    request('/api/reception/update-status', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  subscribeNotificationStream: (onAlert) => {
    const es = new EventSource(`${API_BASE}/api/notifications/stream`);
    es.addEventListener('alert', (event) => {
      try {
        onAlert(JSON.parse(event.data));
      } catch {
        // ignore malformed chunk
      }
    });
    return es;
  },
};
