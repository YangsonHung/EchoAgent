import type { QueryClient } from '@tanstack/react-query';
import type { ConversationRead } from '@/lib/api/generated/models';
import { listConversations, queryKeys } from '@/lib/api/sdk';

const INITIAL_SYNC_RETRY_DELAY_MS = 1000;
const INITIAL_SYNC_RETRY_TIMES = 8;

type RefreshConversationsAfterSettingsSaveOptions = {
  delayMs?: number;
  retryTimes?: number;
  loadConversations?: () => Promise<ConversationRead[]>;
};

export async function refreshConversationsAfterSettingsSave(
  queryClient: QueryClient,
  options: RefreshConversationsAfterSettingsSaveOptions = {}
): Promise<ConversationRead[]> {
  const {
    delayMs = INITIAL_SYNC_RETRY_DELAY_MS,
    retryTimes = INITIAL_SYNC_RETRY_TIMES,
    loadConversations = listConversations,
  } = options;

  let conversations = await fetchLatestConversations(queryClient, loadConversations);

  for (let attempt = 0; attempt < retryTimes; attempt += 1) {
    if (conversations.length > 0) {
      return conversations;
    }

    await delay(delayMs);
    conversations = await fetchLatestConversations(queryClient, loadConversations);
  }

  return conversations;
}

async function fetchLatestConversations(
  queryClient: QueryClient,
  loadConversations: () => Promise<ConversationRead[]>
) {
  const conversations = await loadConversations();
  queryClient.setQueryData(queryKeys.conversations, conversations);
  return conversations;
}

function delay(ms: number) {
  return new Promise<void>((resolve) => {
    window.setTimeout(resolve, ms);
  });
}
