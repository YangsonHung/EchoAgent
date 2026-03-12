import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { ConversationPanel } from "@/components/workbench/conversation-panel";
import type { ConversationRead, MessageRead } from "@/lib/api/generated/models";
import type { StreamDraft } from "@/lib/sse";

const conversation: ConversationRead = {
  id: "conversation-1",
  title: "微信成交线索",
  platform: "wechat",
  remote_conversation_id: "wx-001",
  last_message_at: "2026-03-09T12:00:00.000Z",
  status: "active",
  sync_mode: "incremental",
};

const messages: MessageRead[] = [
  {
    id: "message-1",
    conversation_id: "conversation-1",
    content: "你好，我想咨询一下库存。",
    occurred_at: "2026-03-09T11:00:00.000Z",
    remote_message_id: null,
    role: "user",
    sender_type: "platform_user",
    status: "received",
  },
];

const streamDrafts: StreamDraft[] = [
  {
    id: "draft-1",
    content: "这边还有体验装，正在为你确认库存。",
    createdAt: Date.now(),
    status: "streaming",
  },
];

describe("ConversationPanel", () => {
  it("submits manual replies in manual mode", async () => {
    const user = userEvent.setup();
    const onSubmitMessage = vi.fn();

    render(
      <ConversationPanel
        conversation={conversation}
        isComposerDisabled={false}
        messages={messages}
        onSubmitMessage={onSubmitMessage}
        streamDrafts={[]}
        streamState="idle"
      />
    );

    await user.type(screen.getByPlaceholderText("输入要发送给对方的回复内容"), "我现在帮你查库存。");
    await user.click(screen.getByRole("button", { name: "发送回复" }));

    expect(onSubmitMessage).toHaveBeenCalledWith("我现在帮你查库存。");
  });

  it("renders streaming drafts and disables composer in automatic mode", async () => {
    render(
      <ConversationPanel
        conversation={conversation}
        isComposerDisabled
        messages={messages}
        onSubmitMessage={() => undefined}
        streamDrafts={streamDrafts}
        streamState="connected"
      />
    );

    expect(screen.getByText("自动回复已开启，人工输入框已锁定。若要接管，请先在侧栏或设置页切换到人工模式。")).toBeVisible();
    expect(screen.getByText("这边还有体验装，正在为你确认库存。")).toBeVisible();
    expect(screen.getByPlaceholderText("自动模式下不可手动发送消息")).toBeDisabled();
  });

  it("renders waiting chat shell when no conversation is available", async () => {
    render(
      <ConversationPanel
        conversation={null}
        emptyStateMode="manual"
        isComposerDisabled
        messages={[]}
        onSubmitMessage={() => undefined}
        streamDrafts={[]}
        streamState="idle"
      />
    );

    expect(screen.getByText("会话准备中")).toBeVisible();
    expect(screen.getByText("系统正在等待第三方调用接口推送消息。")).toBeVisible();
    expect(screen.getByText(/当前模式：/)).toBeVisible();
    expect(screen.getByPlaceholderText("当前没有可回复的会话，正在等待首条消息...")).toBeDisabled();
  });

  it("auto scrolls to bottom when new messages arrive", async () => {
    const { container, rerender } = render(
      <ConversationPanel
        conversation={conversation}
        isComposerDisabled={false}
        messages={messages}
        onSubmitMessage={() => undefined}
        streamDrafts={[]}
        streamState="connected"
      />
    );

    const messagesViewport = container.querySelector("div.overflow-y-auto");
    expect(messagesViewport).not.toBeNull();
    if (!messagesViewport) {
      return;
    }

    Object.defineProperty(messagesViewport, "scrollHeight", {
      configurable: true,
      value: 900,
    });
    Object.defineProperty(messagesViewport, "scrollTop", {
      configurable: true,
      writable: true,
      value: 100,
    });

    rerender(
      <ConversationPanel
        conversation={conversation}
        isComposerDisabled={false}
        messages={[
          ...messages,
          {
            id: "message-2",
            conversation_id: "conversation-1",
            content: "我们现在还有现货，今天可以发出。",
            occurred_at: "2026-03-09T11:05:00.000Z",
            remote_message_id: null,
            role: "assistant",
            sender_type: "agent",
            status: "sent",
          },
        ]}
        onSubmitMessage={() => undefined}
        streamDrafts={[]}
        streamState="connected"
      />
    );

    await waitFor(() => {
      expect(messagesViewport.scrollTop).toBe(900);
    });
  });
});
