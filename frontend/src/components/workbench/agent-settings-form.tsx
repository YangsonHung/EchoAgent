import { useEffect, useMemo, useState } from 'react';
import type { AgentProfile } from '@/lib/api/sdk';
import {
  personaPromptPresets,
  stylePromptPresets,
  type PromptPreset,
} from './agent-prompt-presets';
import { Button } from '../ui/button';

type AgentSettingsFormProps = {
  errorMessage?: string | null;
  initialValue: AgentProfile;
  isSaving?: boolean;
  onSubmit: (value: AgentProfile) => Promise<void> | void;
};

type PromptInputMode = 'preset' | 'manual';

const fieldClassName =
  'mt-2 w-full rounded-2xl border bg-background px-4 py-3 text-sm text-foreground outline-none transition focus:border-primary/60 focus:ring-2 focus:ring-primary/20';
const tabContainerClassName = 'inline-flex rounded-2xl border bg-background p-1';
const tabClassName = 'rounded-xl px-3 py-1.5 text-sm transition';

const LOCKED_PLATFORM: AgentProfile['active_platform'] = 'wechat';

function getTabClassName(isActive: boolean) {
  return `${tabClassName} ${
    isActive
      ? 'bg-primary text-primary-foreground shadow-sm'
      : 'text-muted-foreground hover:text-foreground'
  }`;
}

function normalizePrompt(value: string) {
  return value.trim().replace(/\s+/g, ' ');
}

function findPresetIdByPrompt(prompt: string, presets: PromptPreset[]) {
  const normalizedPrompt = normalizePrompt(prompt);
  if (!normalizedPrompt) {
    return '';
  }

  return presets.find((item) => normalizePrompt(item.prompt) === normalizedPrompt)?.id ?? '';
}

export function AgentSettingsForm({
  errorMessage,
  initialValue,
  isSaving = false,
  onSubmit,
}: AgentSettingsFormProps) {
  const [formValue, setFormValue] = useState<AgentProfile>({
    ...initialValue,
    active_platform: LOCKED_PLATFORM,
  });
  const [personaMode, setPersonaMode] = useState<PromptInputMode>('preset');
  const [styleMode, setStyleMode] = useState<PromptInputMode>('preset');
  const [selectedPersonaPresetId, setSelectedPersonaPresetId] = useState('');
  const [selectedStylePresetId, setSelectedStylePresetId] = useState('');

  useEffect(() => {
    setFormValue({
      ...initialValue,
      active_platform: LOCKED_PLATFORM,
    });
    setPersonaMode('preset');
    setStyleMode('preset');
    setSelectedPersonaPresetId(findPresetIdByPrompt(initialValue.persona_prompt, personaPromptPresets));
    setSelectedStylePresetId(findPresetIdByPrompt(initialValue.style_prompt, stylePromptPresets));
  }, [initialValue]);

  const selectedPersonaPreset = useMemo(
    () => personaPromptPresets.find((item) => item.id === selectedPersonaPresetId) ?? null,
    [selectedPersonaPresetId]
  );
  const selectedStylePreset = useMemo(
    () => stylePromptPresets.find((item) => item.id === selectedStylePresetId) ?? null,
    [selectedStylePresetId]
  );

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    await onSubmit({
      ...formValue,
      active_platform: LOCKED_PLATFORM,
    });
  }

  return (
    <form className="space-y-6" onSubmit={handleSubmit}>
      <fieldset className="space-y-6" disabled={isSaving}>
        <label className="block">
          <span className="text-sm font-medium text-foreground">平台</span>
          <select
            aria-label="平台"
            className={`${fieldClassName} cursor-not-allowed bg-muted/30 text-muted-foreground disabled:opacity-100`}
            disabled
            value={LOCKED_PLATFORM}
          >
            <option value="wechat">微信</option>
          </select>
          <p className="mt-2 text-xs text-muted-foreground">当前已支持微信</p>
        </label>

        <section aria-label="Agent 人设配置" className="space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <span className="text-sm font-medium text-foreground">Agent 人设</span>
            <div aria-label="Agent 人设输入模式" className={tabContainerClassName} role="tablist">
              <button
                aria-selected={personaMode === 'preset'}
                className={getTabClassName(personaMode === 'preset')}
                onClick={() => setPersonaMode('preset')}
                role="tab"
                type="button"
              >
                选择预设
              </button>
              <button
                aria-selected={personaMode === 'manual'}
                className={getTabClassName(personaMode === 'manual')}
                onClick={() => setPersonaMode('manual')}
                role="tab"
                type="button"
              >
                手动输入
              </button>
            </div>
          </div>

          {personaMode === 'preset' ? (
            <div>
              <label className="block">
                <span className="text-sm font-medium text-foreground">人设预设</span>
                <select
                  aria-label="人设预设"
                  className={fieldClassName}
                  onChange={(event) => {
                    const nextPresetId = event.target.value;
                    setSelectedPersonaPresetId(nextPresetId);

                    const nextPreset = personaPromptPresets.find((item) => item.id === nextPresetId);
                    if (!nextPreset) {
                      return;
                    }

                    setFormValue((current) => ({
                      ...current,
                      persona_prompt: nextPreset.prompt,
                    }));
                  }}
                  value={selectedPersonaPresetId}
                >
                  <option value="">请选择人设预设</option>
                  {personaPromptPresets.map((preset) => (
                    <option key={preset.id} value={preset.id}>
                      {preset.name}
                    </option>
                  ))}
                </select>
              </label>
              <p className="mt-2 text-xs leading-6 text-muted-foreground">
                {selectedPersonaPreset
                  ? `说明：${selectedPersonaPreset.description}`
                  : '选择一个人设预设后，会自动覆盖人设内容。'}
              </p>
            </div>
          ) : (
            <label className="block">
              <span className="text-sm font-medium text-foreground">Agent 人设输入</span>
              <textarea
                aria-label="Agent 人设输入"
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
          )}
        </section>

        <section aria-label="回复风格配置" className="space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <span className="text-sm font-medium text-foreground">回复风格</span>
            <div aria-label="回复风格输入模式" className={tabContainerClassName} role="tablist">
              <button
                aria-selected={styleMode === 'preset'}
                className={getTabClassName(styleMode === 'preset')}
                onClick={() => setStyleMode('preset')}
                role="tab"
                type="button"
              >
                选择预设
              </button>
              <button
                aria-selected={styleMode === 'manual'}
                className={getTabClassName(styleMode === 'manual')}
                onClick={() => setStyleMode('manual')}
                role="tab"
                type="button"
              >
                手动输入
              </button>
            </div>
          </div>

          {styleMode === 'preset' ? (
            <div>
              <label className="block">
                <span className="text-sm font-medium text-foreground">回复风格预设</span>
                <select
                  aria-label="回复风格预设"
                  className={fieldClassName}
                  onChange={(event) => {
                    const nextPresetId = event.target.value;
                    setSelectedStylePresetId(nextPresetId);

                    const nextPreset = stylePromptPresets.find((item) => item.id === nextPresetId);
                    if (!nextPreset) {
                      return;
                    }

                    setFormValue((current) => ({
                      ...current,
                      style_prompt: nextPreset.prompt,
                    }));
                  }}
                  value={selectedStylePresetId}
                >
                  <option value="">请选择回复风格预设</option>
                  {stylePromptPresets.map((preset) => (
                    <option key={preset.id} value={preset.id}>
                      {preset.name}
                    </option>
                  ))}
                </select>
              </label>
              <p className="mt-2 text-xs leading-6 text-muted-foreground">
                {selectedStylePreset
                  ? `说明：${selectedStylePreset.description}`
                  : '选择一个风格预设后，会自动覆盖回复风格内容。'}
              </p>
            </div>
          ) : (
            <label className="block">
              <span className="text-sm font-medium text-foreground">回复风格输入</span>
              <textarea
                aria-label="回复风格输入"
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
          )}
        </section>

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
