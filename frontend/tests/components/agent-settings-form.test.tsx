import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { AgentSettingsForm } from "@/components/workbench/agent-settings-form";
import type { AgentProfile } from "@/lib/api/sdk";

const baseProfile: AgentProfile = {
  id: "profile-1",
  persona_prompt: "Warm persona",
  style_prompt: "Short sentences",
  preset_name: "sales",
  active_platform: "wechat",
  auto_reply_enabled: true,
  default_model_key: "reply-primary",
};

describe("AgentSettingsForm", () => {
  it("submits edited settings", async () => {
    const user = userEvent.setup();
    const onSubmit = vi.fn();

    render(<AgentSettingsForm initialValue={baseProfile} onSubmit={onSubmit} />);

    await user.clear(screen.getByLabelText("默认模型 key"));
    await user.type(screen.getByLabelText("默认模型 key"), "sales-model");
    await user.click(screen.getByLabelText("切换自动回复"));
    await user.click(screen.getByRole("button", { name: "保存设置" }));

    expect(onSubmit).toHaveBeenCalledWith(
      expect.objectContaining({
        auto_reply_enabled: false,
        default_model_key: "sales-model",
      })
    );
  });
});
