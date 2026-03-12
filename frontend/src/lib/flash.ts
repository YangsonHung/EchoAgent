const FLASH_MESSAGE_KEY = 'echoagent.flash-message';

export type FlashMessage = {
  level: 'success';
  text: string;
};

export function setFlashMessage(message: FlashMessage) {
  if (typeof window === 'undefined') {
    return;
  }

  window.sessionStorage.setItem(FLASH_MESSAGE_KEY, JSON.stringify(message));
}

export function clearFlashMessage() {
  if (typeof window === 'undefined') {
    return;
  }

  window.sessionStorage.removeItem(FLASH_MESSAGE_KEY);
}

export function consumeFlashMessage() {
  if (typeof window === 'undefined') {
    return null;
  }

  const raw = window.sessionStorage.getItem(FLASH_MESSAGE_KEY);
  if (!raw) {
    return null;
  }

  window.sessionStorage.removeItem(FLASH_MESSAGE_KEY);

  try {
    const message = JSON.parse(raw) as Partial<FlashMessage>;
    if (message.level === 'success' && typeof message.text === 'string') {
      return message as FlashMessage;
    }
  } catch {
    // Ignore malformed storage values and treat them as absent.
  }

  return null;
}
