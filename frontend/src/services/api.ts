import axios from 'axios';

const API_BASE = import.meta.env.VITE_API_URL || '/api/v1';

let accessTokenMemory: string | null = localStorage.getItem('immo_access_token');

export function setAccessToken(token: string | null) {
  accessTokenMemory = token;
  if (token) {
    localStorage.setItem('immo_access_token', token);
  } else {
    localStorage.removeItem('immo_access_token');
  }
}

export function getAccessToken(): string | null {
  return accessTokenMemory;
}

function getCookie(name: string): string | null {
  const match = document.cookie.match(new RegExp(`(^| )${name}=([^;]+)`));
  return match ? decodeURIComponent(match[2]) : null;
}

export const api = axios.create({
  baseURL: API_BASE,
  withCredentials: true,
  headers: {
    'Content-Type': 'application/json',
  },
});

api.interceptors.request.use((config) => {
  if (accessTokenMemory) {
    config.headers.Authorization = `Bearer ${accessTokenMemory}`;
  }
  const csrf = getCookie('csrf_token');
  if (csrf && config.method && ['post', 'put', 'patch', 'delete'].includes(config.method.toLowerCase())) {
    config.headers['X-CSRF-Token'] = csrf;
  }
  return config;
});

let refreshingPromise: Promise<string | null> | null = null;

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config;
    if (
      error.response?.status === 401 &&
      !original._retry &&
      !original.url?.includes('/auth/login') &&
      !original.url?.includes('/auth/refresh') &&
      !original.url?.includes('/auth/register')
    ) {
      original._retry = true;
      try {
        if (!refreshingPromise) {
          refreshingPromise = api
            .post('/auth/refresh')
            .then((res) => {
              const nextToken = res.data?.access_token as string | undefined;
              if (nextToken) {
                setAccessToken(nextToken);
                return nextToken;
              }
              return null;
            })
            .catch(() => {
              setAccessToken(null);
              return null;
            })
            .finally(() => {
              refreshingPromise = null;
            });
        }
        const newTok = await refreshingPromise;
        if (newTok) {
          original.headers.Authorization = `Bearer ${newTok}`;
          return api(original);
        }
      } catch {
        setAccessToken(null);
      }
    }
    return Promise.reject(error);
  }
);
