import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { createFileRoute } from '@tanstack/react-router';
import { AgentSettingsForm } from '@/components/workbench/agent-settings-form';
import { getApiErrorMessage } from '@/lib/api/errors';
import { getAgentSettings, queryKeys, updateAgentSettings } from '@/lib/api/sdk';

export const Route = createFileRoute('/app/settings')({
  component: AgentSettingsPage,
});

function AgentSettingsPage() {
  const queryClient = useQueryClient();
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
    <section className="rounded-[2rem] border bg-card/94 px-6 py-6 shadow-[0_12px_40px_rgba(41,61,49,0.08)]">
      <div className="max-w-4xl">
        <div className="text-xs font-semibold uppercase tracking-[0.24em] text-muted-foreground">
          Agent Settings
        </div>
        <h1 className="mt-3 text-3xl font-semibold tracking-[-0.03em] text-foreground">
          配置你的默认回复策略
        </h1>
        <p className="mt-4 max-w-2xl text-sm leading-7 text-muted-foreground">
          这里的设置会成为自动回复任务的默认上下文，包括人设、风格、活动平台、自动/人工模式以及默认模型 key。
        </p>
      </div>

      <div className="mt-8 max-w-4xl">
        {settingsQuery.data ? (
          <AgentSettingsForm
            errorMessage={updateMutation.error ? getApiErrorMessage(updateMutation.error) : null}
            initialValue={settingsQuery.data}
            isSaving={updateMutation.isPending}
            onSubmit={async (value) => {
              const next = await updateMutation.mutateAsync({
                persona_prompt: value.persona_prompt,
                style_prompt: value.style_prompt,
                preset_name: value.preset_name,
                active_platform: value.active_platform,
                auto_reply_enabled: value.auto_reply_enabled,
                default_model_key: value.default_model_key,
              });
              queryClient.setQueryData(queryKeys.agentSettings, next);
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
