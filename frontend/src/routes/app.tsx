import { Outlet, createFileRoute, redirect, useLocation, useNavigate } from '@tanstack/react-router';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useEffect, useState } from 'react';
import { ConversationSidebar } from '@/components/workbench/conversation-sidebar';
import { getApiErrorMessage } from '@/lib/api/errors';
import {
  getAgentSettings,
  getReplyMode,
  listConversations,
  queryKeys,
  updateAgentSettings,
  type ReplyMode,
} from '@/lib/api/sdk';
import { useAuth } from '@/lib/auth';
import { getConversationsRefetchInterval } from '@/lib/conversation-polling';
import { consumeFlashMessage, type FlashMessage } from '@/lib/flash';
import { hasAccessToken } from '@/lib/session';

export const Route = createFileRoute('/app')({
  beforeLoad: ({ location }) => {
    if (!hasAccessToken()) {
      throw redirect({
        to: '/login',
        search: {
          redirectTo: location.href,
        },
      });
    }
  },
  component: AppLayout,
});

function AppLayout() {
  const location = useLocation();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { isLoading, signOut, user } = useAuth();
  const [flashMessage, setFlashMessage] = useState<FlashMessage | null>(null);
  const conversationsQuery = useQuery({
    queryKey: queryKeys.conversations,
    queryFn: listConversations,
    refetchInterval: (query) => getConversationsRefetchInterval(query.state.data),
    refetchIntervalInBackground: true,
  });
  const settingsQuery = useQuery({
    queryKey: queryKeys.agentSettings,
    queryFn: getAgentSettings,
  });

  const switchModeMutation = useMutation({
    mutationFn: async (nextMode: ReplyMode) => {
      const current = settingsQuery.data;

      if (!current) {
        return current;
      }

      return updateAgentSettings({
        persona_prompt: current.persona_prompt,
        style_prompt: current.style_prompt,
        preset_name: current.preset_name,
        active_platform: current.active_platform,
        auto_reply_enabled: nextMode === 'automatic',
        default_model_key: current.default_model_key,
      });
    },
    onSuccess: async (settings) => {
      if (!settings) {
        return;
      }

      queryClient.setQueryData(queryKeys.agentSettings, settings);
      await queryClient.invalidateQueries({ queryKey: queryKeys.conversations });
    },
  });

  useEffect(() => {
    if (!isLoading && !user) {
      void navigate({ to: '/login', replace: true });
    }
  }, [isLoading, navigate, user]);

  useEffect(() => {
    const nextMessage = consumeFlashMessage();
    if (!nextMessage) {
      return;
    }

    setFlashMessage(nextMessage);
  }, [location.pathname]);

  useEffect(() => {
    if (!flashMessage) {
      return;
    }

    const timer = window.setTimeout(() => {
      setFlashMessage(null);
    }, 3200);

    return () => {
      window.clearTimeout(timer);
    };
  }, [flashMessage]);

  async function handleSignOut() {
    await signOut();
    await navigate({ to: '/login', replace: true });
  }

  const selectedConversationId = location.pathname.startsWith('/app/conversations/')
    ? location.pathname.split('/').at(-1)
    : undefined;

  if (isLoading || !user) {
    return (
      <main className="flex min-h-screen items-center justify-center">
        <div className="rounded-full border border-border/70 bg-card/90 px-4 py-2 text-sm text-muted-foreground">
          正在载入工作台...
        </div>
      </main>
    );
  }

  return (
    <main className="min-h-screen px-3 py-3 sm:px-4 sm:py-4">
      <div className="mx-auto grid min-h-[calc(100vh-1.5rem)] max-w-[1560px] gap-3 lg:grid-cols-[300px_minmax(0,1fr)] lg:gap-4">
        <ConversationSidebar
          conversations={conversationsQuery.data ?? []}
          currentMode={getReplyMode(settingsQuery.data ?? { auto_reply_enabled: true })}
          isSwitchingMode={switchModeMutation.isPending}
          onSignOut={handleSignOut}
          onToggleMode={async (nextMode) => {
            await switchModeMutation.mutateAsync(nextMode);
          }}
          selectedConversationId={selectedConversationId}
          user={user}
        />
        <section className="flex min-h-[64vh] flex-col overflow-hidden rounded-[1.3rem] border border-border/70 bg-card/82 backdrop-blur-sm">
          {flashMessage ? (
            <div className="mx-3 mt-3 rounded-2xl border border-emerald-500/35 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-700 dark:text-emerald-300">
              {flashMessage.text}
            </div>
          ) : null}
          {switchModeMutation.error ? (
            <div className="mx-3 mt-3 rounded-2xl border border-destructive/40 bg-destructive/10 px-4 py-3 text-sm text-destructive">
              {getApiErrorMessage(switchModeMutation.error)}
            </div>
          ) : null}
          <div className="flex-1 overflow-hidden p-3 sm:p-4">
            <Outlet />
          </div>
        </section>
      </div>
    </main>
  );
}
