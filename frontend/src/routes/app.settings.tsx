import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Link, createFileRoute, useNavigate } from '@tanstack/react-router';
import { useState } from 'react';
import { AgentSettingsForm } from '@/components/workbench/agent-settings-form';
import { getApiErrorMessage } from '@/lib/api/errors';
import { clearFlashMessage, setFlashMessage } from '@/lib/flash';
import { getAgentSettings, queryKeys, updateAgentSettings } from '@/lib/api/sdk';
import { refreshConversationsAfterSettingsSave } from '@/lib/refresh-conversations-after-settings-save';
import { type ThemeMode, useTheme } from '@/lib/theme';
import { cn } from '@/lib/utils';

export const Route = createFileRoute('/app/settings')({
  component: AgentSettingsPage,
});

const POST_SAVE_REFRESH_ERROR_MESSAGE =
  'Agent 设置已保存，但刷新会话列表失败，请稍后从侧边栏手动进入会话。';
const THEME_OPTIONS: Array<{ value: ThemeMode; label: string; description: string }> = [
  {
    value: 'system',
    label: '系统',
    description: '跟随设备主题',
  },
  {
    value: 'light',
    label: '浅色',
    description: '明亮工作台',
  },
  {
    value: 'dark',
    label: '深色',
    description: '低亮环境',
  },
];

function AgentSettingsPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { mode, resolvedTheme, setMode } = useTheme();
  const [isFinishingSave, setIsFinishingSave] = useState(false);
  const [postSaveErrorMessage, setPostSaveErrorMessage] = useState<string | null>(null);
  const settingsQuery = useQuery({
    queryKey: queryKeys.agentSettings,
    queryFn: getAgentSettings,
  });
  const updateMutation = useMutation({
    mutationFn: updateAgentSettings,
    onSuccess: (settings) => {
      queryClient.setQueryData(queryKeys.agentSettings, settings);
    },
  });

  return (
    <section className="h-full overflow-y-auto rounded-[1.2rem] border border-border/70 bg-card/92 px-5 py-5 sm:px-6">
      <div className="max-w-4xl">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="text-xs font-semibold uppercase tracking-[0.22em] text-muted-foreground">
            Agent Settings
          </div>
          <Link
            className="rounded-full border border-border/70 bg-background/70 px-3 py-1.5 text-xs font-semibold text-muted-foreground transition hover:border-primary/35 hover:text-foreground"
            to="/app"
          >
            返回工作台
          </Link>
        </div>
        <h1 className="mt-3 text-3xl font-semibold tracking-[-0.02em] text-foreground">
          配置你的默认回复策略
        </h1>
        <p className="mt-4 max-w-2xl text-sm leading-7 text-muted-foreground">
          这里的设置会成为自动回复任务的默认上下文，包括人设、风格、活动平台、自动/人工模式以及默认模型 key。
        </p>
      </div>

      <div className="mt-6 max-w-4xl rounded-2xl border border-border/70 bg-background/70 p-4">
        <div className="text-xs font-semibold uppercase tracking-[0.2em] text-muted-foreground">
          外观主题
        </div>
        <div className="mt-3 grid grid-cols-3 gap-2">
          {THEME_OPTIONS.map((option) => (
            <button
              className={cn(
                'rounded-xl border px-3 py-2 text-left text-sm transition',
                mode === option.value
                  ? 'border-primary/50 bg-primary/15 text-foreground'
                  : 'border-border/70 bg-background/70 text-muted-foreground hover:border-primary/30 hover:text-foreground'
              )}
              key={option.value}
              onClick={() => {
                setMode(option.value);
              }}
              type="button"
            >
              <div className="font-semibold">{option.label}</div>
              <div className="mt-1 text-xs opacity-80">{option.description}</div>
            </button>
          ))}
        </div>
        <p className="mt-3 text-xs text-muted-foreground">
          当前生效主题：
          <span className="ml-1 font-semibold text-foreground">
            {resolvedTheme === 'dark' ? '深色' : '浅色'}
          </span>
          （{mode === 'system' ? '跟随系统' : '手动指定'}）
        </p>
      </div>

      <div className="mt-6 max-w-4xl">
        {settingsQuery.data ? (
          <AgentSettingsForm
            errorMessage={
              postSaveErrorMessage ??
              (updateMutation.error ? getApiErrorMessage(updateMutation.error) : null)
            }
            initialValue={settingsQuery.data}
            isSaving={updateMutation.isPending || isFinishingSave}
            onSubmit={async (value) => {
              clearFlashMessage();
              setPostSaveErrorMessage(null);
              await updateMutation.mutateAsync({
                persona_prompt: value.persona_prompt,
                style_prompt: value.style_prompt,
                preset_name: value.preset_name,
                active_platform: value.active_platform,
                auto_reply_enabled: value.auto_reply_enabled,
                default_model_key: value.default_model_key,
              });

              setIsFinishingSave(true);

              try {
                const conversations = await refreshConversationsAfterSettingsSave(queryClient);
                const firstConversation = conversations[0];

                if (firstConversation) {
                  setFlashMessage({
                    level: 'success',
                    text: 'Agent 设置已保存，已跳转到最新会话。',
                  });
                  await navigate({
                    to: '/app/conversations/$conversationId',
                    params: { conversationId: firstConversation.id },
                    replace: true,
                  });
                  return;
                }

                setFlashMessage({
                  level: 'success',
                  text: 'Agent 设置已保存，正在等待第三方发送首条消息。',
                });
                await navigate({ to: '/app', replace: true });
              } catch {
                clearFlashMessage();
                setIsFinishingSave(false);
                setPostSaveErrorMessage(POST_SAVE_REFRESH_ERROR_MESSAGE);
              }
            }}
          />
        ) : (
          <div className="rounded-2xl border bg-background px-4 py-8 text-sm text-muted-foreground">
            正在读取设置...
          </div>
        )}
      </div>
    </section>
  );
}
