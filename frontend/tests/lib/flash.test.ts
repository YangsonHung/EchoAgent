import { clearFlashMessage, consumeFlashMessage, setFlashMessage } from '@/lib/flash';

describe('flash', () => {
  it('stores and consumes a flash message once', () => {
    setFlashMessage({
      level: 'success',
      text: 'Agent 设置已保存',
    });

    expect(consumeFlashMessage()).toEqual({
      level: 'success',
      text: 'Agent 设置已保存',
    });
    expect(consumeFlashMessage()).toBeNull();
  });

  it('clears a stored flash message explicitly', () => {
    setFlashMessage({
      level: 'success',
      text: '稍后跳转',
    });

    clearFlashMessage();

    expect(consumeFlashMessage()).toBeNull();
  });
});
