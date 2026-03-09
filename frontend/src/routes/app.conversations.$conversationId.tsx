import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { createFileRoute } from '@tanstack/react-router';
import { ConversationPanel } from '@/components/workbench/conversation-panel';
import { getApiErrorMessage } from '@/lib/api/errors';
import {
  createManualMessage,
  getAgentSettings,
  getConversation,
  listConversationMessages,
  queryKeys,
} from '@/lib/api/sdk';
import { useConversationStream } from '@/lib/sse';

export const Route = createFileRoute('/app/conversations/$conversationId')({
  component: ConversationDetailPage,
});

function ConversationDetailPage() {
  const { conversationId } = Route.useParams();
  const queryClient = useQueryClient();
  const conversationQuery = useQuery({
    queryKey: queryKeys.conversation(conversationId),
    queryFn: () => getConversation(conversationId),
  });
  const messagesQuery = useQuery({
    queryKey: queryKeys.messages(conversationId),
    queryFn: () => listConversationMessages(conversationId),
  });
  const settingsQuery = useQuery({
    queryKey: queryKeys.agentSettings,
    queryFn: getAgentSettings,
  });
  const sendMutation = useMutation({
    mutationFn: async (content: string) => createManualMessage(conversationId, { content }),
    onSuccess: async () => {
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: queryKeys.messages(conversationId) }),
        queryClient.invalidateQueries({ queryKey: queryKeys.conversation(conversationId) }),
        queryClient.invalidateQueries({ queryKey: queryKeys.conversations }),
      ]);
    },
  });
  const stream = useConversationStream(
    conversationId,
    settingsQuery.data?.auto_reply_enabled ?? false
  );

  return (
    <ConversationPanel
      conversation={conversationQuery.data?.conversation ?? null}
      errorMessage={sendMutation.error ? getApiErrorMessage(sendMutation.error) : null}
      isComposerDisabled={settingsQuery.data?.auto_reply_enabled ?? true}
      isSubmitting={sendMutation.isPending}
      messages={messagesQuery.data ?? conversationQuery.data?.messages ?? []}
      onSubmitMessage={async (content) => {
        await sendMutation.mutateAsync(content);
      }}
      streamDrafts={stream.drafts}
      streamError={stream.lastError}
      streamState={stream.connectionState}
    />
  );
}
