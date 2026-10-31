const API_BASE = import.meta.env.VITE_API_BASE || '/api';

async function request(path, options = {}) {
  const url = `${API_BASE}${path}`;
  const config = {
    headers: {
      'Content-Type': 'application/json',
      ...(options.headers || {}),
    },
    ...options,
  };

  if (config.body && typeof config.body === 'object') {
    config.body = JSON.stringify(config.body);
  }

  const response = await fetch(url, config);
  const contentType = response.headers.get('content-type') || '';
  let data = null;

  if (contentType.includes('application/json')) {
    data = await response.json();
  } else {
    const text = await response.text();
    data = text ? { message: text } : null;
  }

  if (!response.ok) {
    const message =
      (data && (data.detail || data.message || data.error)) ||
      `Request failed with status ${response.status}`;
    const error = new Error(typeof message === 'string' ? message : JSON.stringify(message));
    error.status = response.status;
    error.data = data;
    throw error;
  }

  return data;
}

export const api = {
  get: (path) => request(path),
  post: (path, body) => request(path, { method: 'POST', body }),
  put: (path, body) => request(path, { method: 'PUT', body }),
  del: (path) => request(path, { method: 'DELETE' }),
};

export function getList(path, detailed = true) {
  const sep = path.includes('?') ? '&' : '?';
  return api.get(`${path}${sep}detailed=${detailed}`);
}

export function extractItems(data, keys) {
  if (Array.isArray(data)) {
    return data;
  }
  if (data && typeof data === 'object') {
    for (const key of keys) {
      if (Array.isArray(data[key])) {
        return data[key];
      }
    }
    // paginated
    if (Array.isArray(data.data)) {
      return data.data;
    }
  }
  return [];
}

export function extractItem(data, keys) {
  if (Array.isArray(data)) {
    return data[0] || null;
  }
  if (data && typeof data === 'object') {
    for (const key of keys) {
      if (data[key] && typeof data[key] === 'object' && !Array.isArray(data[key])) {
        return data[key];
      }
    }
    // if it looks like the entity itself
    if (Object.keys(data).some((k) => ['id', 'name', 'email', 'number'].includes(k))) {
      // but avoid wrapper like payments_ids at top
      const hasId = data.id !== undefined;
      if (hasId && !Array.isArray(data.payments_ids) && !Array.isArray(data.rooms_ids) && !Array.isArray(data.bookings_ids)) {
        // could be wrapper or entity; prefer entity if no other keys look like containers
        const containerKeys = Object.keys(data).filter((k) => Array.isArray(data[k]));
        if (containerKeys.length === 0) {
          return data;
        }
      }
    }
  }
  return null;
}

export function unwrapResponse(data) {
  if (Array.isArray(data)) {
    return data[0] || null;
  }
  if (data && typeof data === 'object') {
    // common wrapper patterns: {room: {...}, bookings_ids: [...]}
    const entityKeys = ['hotel', 'room', 'guest', 'booking', 'payment', 'review', 'amenity'];
    for (const k of entityKeys) {
      if (data[k] && typeof data[k] === 'object') {
        return data[k];
      }
    }
    // if has id and no array containers that are large, treat as entity
    if (data.id !== undefined) {
      const arrays = Object.keys(data).filter((k) => Array.isArray(data[k]));
      if (arrays.length === 0) {
        return data;
      }
    }
  }
  return data;
}
