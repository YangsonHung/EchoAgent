import type { ConversationRead } from './api/generated/models';

export const EMPTY_CONVERSATION_LIST_REFETCH_INTERVAL_MS = 3_000;
export const ACTIVE_CONVERSATION_LIST_REFETCH_INTERVAL_MS = 15_000;

export function getConversationsRefetchInterval(conversations: ConversationRead[] | undefined) {
  if (!conversations || conversations.length === 0) {
    return EMPTY_CONVERSATION_LIST_REFETCH_INTERVAL_MS;
  }

  return ACTIVE_CONVERSATION_LIST_REFETCH_INTERVAL_MS;
}
