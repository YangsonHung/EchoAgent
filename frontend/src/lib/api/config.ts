import axios, { AxiosHeaders } from 'axios';
import { clearAccessToken, getAccessToken } from '../session';

export const apiBaseUrl = import.meta.env.DEV
  ? ''
  : import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:4010';

export const isMockServiceWorkerEnabled = import.meta.env.VITE_API_MOCK === 'msw';

let isConfigured = false;

export function setupApiClient() {
  if (isConfigured) {
    return;
  }

  axios.defaults.baseURL = apiBaseUrl;
  axios.defaults.headers.common.Accept = 'application/json';

  axios.interceptors.request.use((config) => {
    const token = getAccessToken();
    const headers = AxiosHeaders.from(config.headers);

    if (token) {
      headers.set('Authorization', `Bearer ${token}`);
    }

    config.headers = headers;
    return config;
  });

  axios.interceptors.response.use(
    (response) => response,
    (error) => {
      if (axios.isAxiosError(error) && error.response?.status === 401) {
        clearAccessToken();
      }

      return Promise.reject(error);
    }
  );

  isConfigured = true;
}

export function buildApiUrl(path: string) {
  if (!apiBaseUrl) {
    return path;
  }

  return `${apiBaseUrl}${path}`;
}
