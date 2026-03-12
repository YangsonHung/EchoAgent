import {
  ACTIVE_CONVERSATION_LIST_REFETCH_INTERVAL_MS,
  EMPTY_CONVERSATION_LIST_REFETCH_INTERVAL_MS,
  getConversationsRefetchInterval,
} from '@/lib/conversation-polling';
import type { ConversationRead } from '@/lib/api/generated/models';

describe('getConversationsRefetchInterval', () => {
  it('uses fast polling when no conversations are available', () => {
    expect(getConversationsRefetchInterval(undefined)).toBe(
      EMPTY_CONVERSATION_LIST_REFETCH_INTERVAL_MS
    );
    expect(getConversationsRefetchInterval([])).toBe(EMPTY_CONVERSATION_LIST_REFETCH_INTERVAL_MS);
  });

  it('uses slower polling when conversations already exist', () => {
    const conversations: ConversationRead[] = [
      {
        id: 'conv-1',
        title: '客户A',
        platform: 'wechat',
        remote_conversation_id: 'wx-1',
        last_message_at: '2026-03-12T10:00:00.000Z',
        status: 'active',
        sync_mode: 'incremental',
      },
    ];

    expect(getConversationsRefetchInterval(conversations)).toBe(
      ACTIVE_CONVERSATION_LIST_REFETCH_INTERVAL_MS
    );
  });
});
