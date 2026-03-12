import { createFileRoute, useNavigate } from '@tanstack/react-router';
import { useQuery } from '@tanstack/react-query';
import { useEffect } from 'react';
import { ConversationPanel } from '@/components/workbench/conversation-panel';
import { getAgentSettings, listConversations, queryKeys } from '@/lib/api/sdk';

export const Route = createFileRoute('/app/')({
  component: AppIndexPage,
});

function AppIndexPage() {
  const navigate = useNavigate();
  const conversationsQuery = useQuery({
    queryKey: queryKeys.conversations,
    queryFn: listConversations,
  });
  const settingsQuery = useQuery({
    queryKey: queryKeys.agentSettings,
    queryFn: getAgentSettings,
  });

  useEffect(() => {
    const firstConversation = conversationsQuery.data?.[0];

    if (firstConversation) {
      void navigate({
        to: '/app/conversations/$conversationId',
        params: { conversationId: firstConversation.id },
        replace: true,
      });
    }
  }, [conversationsQuery.data, navigate]);

  return (
    <ConversationPanel
      conversation={null}
      emptyStateMode={settingsQuery.data?.auto_reply_enabled ? 'automatic' : 'manual'}
      isComposerDisabled
      messages={[]}
      onSubmitMessage={() => undefined}
      streamDrafts={[]}
      streamState="idle"
    />
  );
}
