import { Outlet, createFileRoute, redirect, useLocation, useNavigate } from '@tanstack/react-router';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useEffect } from 'react';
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
  const conversationsQuery = useQuery({
    queryKey: queryKeys.conversations,
    queryFn: listConversations,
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
        <div className="rounded-full border bg-card px-4 py-2 text-sm text-muted-foreground">
          正在载入工作台...
        </div>
      </main>
    );
  }

  return (
    <main className="min-h-screen bg-[radial-gradient(circle_at_top_left,_rgba(245,123,70,0.16),_transparent_30%),radial-gradient(circle_at_bottom_right,_rgba(47,128,108,0.12),_transparent_32%)] px-4 py-4 sm:px-6">
      <div className="mx-auto grid min-h-[calc(100vh-2rem)] max-w-[1440px] gap-4 lg:grid-cols-[320px_1fr]">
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
        <section className="flex flex-col gap-4">
          {switchModeMutation.error ? (
            <div className="rounded-[1.4rem] border border-destructive/25 bg-destructive/10 px-4 py-3 text-sm text-destructive">
              {getApiErrorMessage(switchModeMutation.error)}
            </div>
          ) : null}
          <Outlet />
        </section>
      </div>
    </main>
  );
}
