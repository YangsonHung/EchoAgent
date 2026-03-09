import { useEffect, useState } from 'react';
import type { AgentProfile } from '@/lib/api/sdk';
import { Button } from '../ui/button';

type AgentSettingsFormProps = {
  errorMessage?: string | null;
  initialValue: AgentProfile;
  isSaving?: boolean;
  onSubmit: (value: AgentProfile) => Promise<void> | void;
};

const fieldClassName =
  'mt-2 w-full rounded-2xl border bg-background px-4 py-3 text-sm text-foreground outline-none transition focus:border-primary/60 focus:ring-2 focus:ring-primary/20';

export function AgentSettingsForm({
  errorMessage,
  initialValue,
  isSaving = false,
  onSubmit,
}: AgentSettingsFormProps) {
  const [formValue, setFormValue] = useState(initialValue);

  useEffect(() => {
    setFormValue(initialValue);
  }, [initialValue]);

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    await onSubmit(formValue);
  }

  return (
    <form className="space-y-6" onSubmit={handleSubmit}>
      <fieldset className="space-y-6" disabled={isSaving}>
        <label className="block">
          <span className="text-sm font-medium text-foreground">Agent 人设</span>
          <textarea
            className={`${fieldClassName} min-h-32 resize-y`}
            onChange={(event) => {
              setFormValue((current) => ({
                ...current,
                persona_prompt: event.target.value,
              }));
            }}
            placeholder="例如：你是一名负责高价值私信转化的品牌顾问，语气专业且友好。"
            value={formValue.persona_prompt}
          />
        </label>

        <label className="block">
          <span className="text-sm font-medium text-foreground">回复风格</span>
          <textarea
            className={`${fieldClassName} min-h-24 resize-y`}
            onChange={(event) => {
              setFormValue((current) => ({
                ...current,
                style_prompt: event.target.value,
              }));
            }}
            placeholder="例如：短句、先给结论、再补一步行动建议。"
            value={formValue.style_prompt}
          />
        </label>

        <div className="grid gap-4 md:grid-cols-2">
          <label className="block">
            <span className="text-sm font-medium text-foreground">预设名称</span>
            <input
              className={fieldClassName}
              onChange={(event) => {
                setFormValue((current) => ({
                  ...current,
                  preset_name: event.target.value.trim() || null,
                }));
              }}
              placeholder="如：成交型 / 售后型"
              value={formValue.preset_name ?? ''}
            />
          </label>

          <label className="block">
            <span className="text-sm font-medium text-foreground">默认模型 key</span>
            <input
              className={fieldClassName}
              onChange={(event) => {
                setFormValue((current) => ({
                  ...current,
                  default_model_key: event.target.value,
                }));
              }}
              placeholder="reply-primary"
              value={formValue.default_model_key}
            />
          </label>
        </div>

        <div className="grid gap-4 md:grid-cols-2">
          <label className="block">
            <span className="text-sm font-medium text-foreground">平台</span>
            <select
              className={fieldClassName}
              onChange={(event) => {
                setFormValue((current) => ({
                  ...current,
                  active_platform: event.target.value as AgentProfile['active_platform'],
                }));
              }}
              value={formValue.active_platform}
            >
              <option value="wechat">微信</option>
              <option value="xiaohongshu">小红书</option>
              <option value="douyin">抖音</option>
            </select>
          </label>

          <label className="flex items-center justify-between rounded-[1.5rem] border bg-background px-4 py-4">
            <div>
              <div className="text-sm font-medium text-foreground">自动回复</div>
              <p className="mt-1 text-xs leading-6 text-muted-foreground">
                开启后工作台会观察流式回复；关闭后可手动发送消息。
              </p>
            </div>
            <button
              aria-label="切换自动回复"
              className={`relative h-7 w-12 rounded-full transition ${
                formValue.auto_reply_enabled ? 'bg-primary' : 'bg-muted'
              }`}
              onClick={() => {
                setFormValue((current) => ({
                  ...current,
                  auto_reply_enabled: !current.auto_reply_enabled,
                }));
              }}
              type="button"
            >
              <span
                className={`absolute top-1 h-5 w-5 rounded-full bg-white shadow transition ${
                  formValue.auto_reply_enabled ? 'left-6' : 'left-1'
                }`}
              />
            </button>
          </label>
        </div>
      </fieldset>

      {errorMessage ? (
        <div className="rounded-2xl border border-destructive/25 bg-destructive/10 px-4 py-3 text-sm text-destructive">
          {errorMessage}
        </div>
      ) : null}

      <div className="flex items-center justify-between">
        <p className="text-sm text-muted-foreground">
          当前模式：{formValue.auto_reply_enabled ? '自动回复' : '人工回复'}
        </p>
        <Button disabled={isSaving || !formValue.default_model_key.trim()} type="submit">
          {isSaving ? '保存中...' : '保存设置'}
        </Button>
      </div>
    </form>
  );
}
