import { QueryClient } from '@tanstack/react-query';
import type { ConversationRead } from '@/lib/api/generated/models';
import { queryKeys } from '@/lib/api/sdk';
import { refreshConversationsAfterSettingsSave } from '@/lib/refresh-conversations-after-settings-save';

function createConversation(id: string): ConversationRead {
  return {
    id,
    platform: 'wechat',
    remote_conversation_id: `remote-${id}`,
    title: `会话 ${id}`,
    last_message_at: '2026-03-11T10:00:00Z',
  };
}

describe('refreshConversationsAfterSettingsSave', () => {
  afterEach(() => {
    vi.useRealTimers();
  });

  it('retries with fresh loads and updates the conversations cache', async () => {
    vi.useFakeTimers();

    const queryClient = new QueryClient({
      defaultOptions: {
        queries: {
          staleTime: 1000 * 60,
        },
      },
    });
    const expected = [createConversation('conversation-1')];
    const loadConversations = vi
      .fn<() => Promise<ConversationRead[]>>()
      .mockResolvedValueOnce([])
      .mockResolvedValueOnce(expected);

    const refreshPromise = refreshConversationsAfterSettingsSave(queryClient, {
      delayMs: 1000,
      retryTimes: 2,
      loadConversations,
    });

    await Promise.resolve();
    expect(loadConversations).toHaveBeenCalledTimes(1);

    await vi.advanceTimersByTimeAsync(1000);

    await expect(refreshPromise).resolves.toEqual(expected);
    expect(loadConversations).toHaveBeenCalledTimes(2);
    expect(queryClient.getQueryData(queryKeys.conversations)).toEqual(expected);
  });
});
