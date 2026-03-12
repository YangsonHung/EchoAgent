import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import {
  personaPromptPresets,
  stylePromptPresets,
} from '@/components/workbench/agent-prompt-presets';
import { AgentSettingsForm } from '@/components/workbench/agent-settings-form';
import type { AgentProfile } from '@/lib/api/sdk';

const baseProfile: AgentProfile = {
  id: 'profile-1',
  persona_prompt: 'Warm persona',
  style_prompt: 'Short sentences',
  preset_name: 'sales',
  active_platform: 'xiaohongshu',
  auto_reply_enabled: true,
  default_model_key: 'reply-primary',
};

describe('AgentSettingsForm', () => {
  it('默认展示预设模式并锁定平台为微信', () => {
    const onSubmit = vi.fn();

    render(<AgentSettingsForm initialValue={baseProfile} onSubmit={onSubmit} />);

    const platformSelect = screen.getByLabelText('平台');
    expect(platformSelect).toBeDisabled();
    expect(platformSelect).toHaveDisplayValue('微信');
    expect(screen.getByText('当前已支持微信')).toBeVisible();

    expect(
      screen.queryByPlaceholderText('例如：你是一名负责高价值私信转化的品牌顾问，语气专业且友好。')
    ).not.toBeInTheDocument();
    expect(screen.queryByPlaceholderText('例如：短句、先给结论、再补一步行动建议。')).not.toBeInTheDocument();
  });

  it('支持预设覆盖并切换手动输入后继续编辑', async () => {
    const user = userEvent.setup();
    const onSubmit = vi.fn();
    const selectedPersonaPreset = personaPromptPresets[1];
    const selectedStylePreset = stylePromptPresets[2];

    render(<AgentSettingsForm initialValue={baseProfile} onSubmit={onSubmit} />);

    await user.selectOptions(screen.getByLabelText('人设预设'), selectedPersonaPreset.id);
    expect(screen.getByText(`说明：${selectedPersonaPreset.description}`)).toBeVisible();

    await user.selectOptions(screen.getByLabelText('回复风格预设'), selectedStylePreset.id);
    expect(screen.getByText(`说明：${selectedStylePreset.description}`)).toBeVisible();

    const personaSection = screen.getByRole('region', { name: 'Agent 人设配置' });
    await user.click(within(personaSection).getByRole('tab', { name: '手动输入' }));

    const personaTextarea = within(personaSection).getByLabelText('Agent 人设输入');
    expect(personaTextarea).toHaveValue(selectedPersonaPreset.prompt);

    await user.clear(personaTextarea);
    await user.type(personaTextarea, '自定义人设输入');

    const styleSection = screen.getByRole('region', { name: '回复风格配置' });
    await user.click(within(styleSection).getByRole('tab', { name: '手动输入' }));

    const styleTextarea = within(styleSection).getByLabelText('回复风格输入');
    expect(styleTextarea).toHaveValue(selectedStylePreset.prompt);

    await user.clear(styleTextarea);
    await user.type(styleTextarea, '自定义风格输入');

    await user.clear(screen.getByLabelText('默认模型 key'));
    await user.type(screen.getByLabelText('默认模型 key'), 'sales-model');
    await user.click(screen.getByLabelText('切换自动回复'));
    await user.click(screen.getByRole('button', { name: '保存设置' }));

    expect(onSubmit).toHaveBeenCalledWith(
      expect.objectContaining({
        persona_prompt: '自定义人设输入',
        style_prompt: '自定义风格输入',
        active_platform: 'wechat',
        auto_reply_enabled: false,
        default_model_key: 'sales-model',
      })
    );
  });

  it('当已保存内容命中预设时会自动回填下拉值', () => {
    const onSubmit = vi.fn();
    const personaPreset = personaPromptPresets[3];
    const stylePreset = stylePromptPresets[4];

    render(
      <AgentSettingsForm
        initialValue={{
          ...baseProfile,
          persona_prompt: personaPreset.prompt,
          style_prompt: stylePreset.prompt,
        }}
        onSubmit={onSubmit}
      />
    );

    expect(screen.getByLabelText('人设预设')).toHaveDisplayValue(personaPreset.name);
    expect(screen.getByLabelText('回复风格预设')).toHaveDisplayValue(stylePreset.name);
  });
});
