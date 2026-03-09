import { setupWorker } from 'msw/browser';
import { handlers } from './handlers';

export async function startMockServiceWorker() {
  const worker = setupWorker(...handlers);

  await worker.start({
    onUnhandledRequest: 'bypass',
    serviceWorker: {
      url: `${import.meta.env.BASE_URL}mockServiceWorker.js`,
    },
  });
}
