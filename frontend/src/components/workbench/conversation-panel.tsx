import { useState } from 'react';
import type { ConversationRead, MessageRead } from '@/lib/api/generated/models';
import type { StreamConnectionState, StreamDraft } from '@/lib/sse';
import { Button } from '../ui/button';

type ConversationPanelProps = {
  conversation: ConversationRead | null;
  errorMessage?: string | null;
  isComposerDisabled: boolean;
  isSubmitting?: boolean;
  messages: MessageRead[];
  onSubmitMessage: (content: string) => Promise<void> | void;
  streamDrafts: StreamDraft[];
  streamError?: string | null;
  streamState: StreamConnectionState;
};

const textareaClassName =
  'w-full rounded-[1.5rem] border bg-background px-4 py-3 text-sm leading-7 text-foreground outline-none transition focus:border-primary/60 focus:ring-2 focus:ring-primary/20';

export function ConversationPanel({
  conversation,
  errorMessage,
  isComposerDisabled,
  isSubmitting = false,
  messages,
  onSubmitMessage,
  streamDrafts,
  streamError,
  streamState,
}: ConversationPanelProps) {
  const [draft, setDraft] = useState('');

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const content = draft.trim();

    if (!content || isComposerDisabled || isSubmitting) {
      return;
    }

    await onSubmitMessage(content);
    setDraft('');
  }

  if (!conversation) {
    return (
      <section className="flex h-full min-h-[60vh] items-center justify-center rounded-[2rem] border border-dashed bg-card/88 p-8 text-center">
        <div>
          <div className="text-sm font-semibold uppercase tracking-[0.24em] text-muted-foreground">
            EchoAgent Workbench
          </div>
          <h2 className="mt-4 text-3xl font-semibold tracking-[-0.03em] text-foreground">
            从左侧选择一个会话
          </h2>
          <p className="mt-4 max-w-lg text-sm leading-7 text-muted-foreground">
            会话详情会展示历史消息、自动回复流以及人工发送入口。你也可以先进入设置页调整人设、风格和默认模型。
          </p>
        </div>
      </section>
    );
  }

  return (
    <section className="flex h-full min-h-[70vh] flex-col rounded-[2rem] border bg-card/94">
      <header className="border-b px-6 py-5">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <h2 className="text-2xl font-semibold tracking-[-0.03em] text-foreground">
              {conversation.title || `会话 ${conversation.remote_conversation_id.slice(0, 8)}`}
            </h2>
            <p className="mt-2 text-sm text-muted-foreground">
              平台 {conversation.platform} · 最近同步 {formatMessageTime(conversation.last_message_at)}
            </p>
          </div>
          <div className="rounded-full bg-secondary px-3 py-2 text-xs font-semibold uppercase tracking-[0.24em] text-secondary-foreground">
            流状态：{streamStateLabel[streamState]}
          </div>
        </div>
      </header>

      <div className="flex-1 space-y-4 overflow-y-auto px-6 py-6">
        {messages.map((message) => (
          <article
            className={`max-w-[80%] rounded-[1.6rem] px-4 py-3 shadow-sm ${
              message.role === 'assistant'
                ? 'ml-auto bg-primary text-primary-foreground'
                : 'bg-secondary text-secondary-foreground'
            }`}
            key={message.id}
          >
            <div className="flex items-center justify-between gap-4 text-[11px] uppercase tracking-[0.2em] opacity-80">
              <span>{message.role === 'assistant' ? labelForSender(message.sender_type) : '对方消息'}</span>
              <span>{statusForMessage(message.status)}</span>
            </div>
            <p className="mt-3 whitespace-pre-wrap text-sm leading-7">{message.content}</p>
            <div className="mt-3 text-[11px] opacity-80">{formatMessageTime(message.occurred_at)}</div>
          </article>
        ))}

        {streamDrafts.map((draftItem) => (
          <article
            className="ml-auto max-w-[80%] rounded-[1.6rem] border border-primary/20 bg-primary/10 px-4 py-3 text-foreground"
            key={draftItem.id}
          >
            <div className="flex items-center justify-between gap-4 text-[11px] uppercase tracking-[0.2em] text-primary">
              <span>自动回复</span>
              <span>{draftItem.status === 'streaming' ? '生成中' : draftItem.status === 'failed' ? '失败' : '已完成'}</span>
            </div>
            <p className="mt-3 whitespace-pre-wrap text-sm leading-7">{draftItem.content || '正在等待模型输出...'}</p>
            {draftItem.error ? <div className="mt-3 text-xs text-destructive">{draftItem.error}</div> : null}
          </article>
        ))}
      </div>

      <div className="space-y-3 border-t px-6 py-5">
        {isComposerDisabled ? (
          <div className="rounded-[1.4rem] border border-primary/25 bg-primary/8 px-4 py-3 text-sm text-foreground">
            自动回复已开启，人工输入框已锁定。若要接管，请先在侧栏或设置页切换到人工模式。
          </div>
        ) : null}
        {streamError ? (
          <div className="rounded-[1.4rem] border border-destructive/25 bg-destructive/10 px-4 py-3 text-sm text-destructive">
            {streamError}
          </div>
        ) : null}
        {errorMessage ? (
          <div className="rounded-[1.4rem] border border-destructive/25 bg-destructive/10 px-4 py-3 text-sm text-destructive">
            {errorMessage}
          </div>
        ) : null}
        <form className="flex flex-col gap-3 md:flex-row" onSubmit={handleSubmit}>
          <textarea
            className={`${textareaClassName} min-h-28 flex-1 resize-none`}
            disabled={isComposerDisabled || isSubmitting}
            onChange={(event) => {
              setDraft(event.target.value);
            }}
            placeholder={isComposerDisabled ? '自动模式下不可手动发送消息' : '输入要发送给对方的回复内容'}
            value={draft}
          />
          <div className="flex md:w-32 md:items-end">
            <Button
              className="w-full"
              disabled={isComposerDisabled || isSubmitting || !draft.trim()}
              type="submit"
            >
              {isSubmitting ? '发送中...' : '发送回复'}
            </Button>
          </div>
        </form>
      </div>
    </section>
  );
}

const streamStateLabel: Record<StreamConnectionState, string> = {
  idle: '未连接',
  connecting: '连接中',
  connected: '已连接',
  reconnecting: '重连中',
  error: '连接异常',
};

function labelForSender(senderType: string) {
  if (senderType === 'human') {
    return '人工回复';
  }

  if (senderType === 'agent') {
    return '自动回复';
  }

  return '系统';
}

function statusForMessage(status: string) {
  if (status === 'sent') {
    return '已发送';
  }

  if (status === 'received') {
    return '已接收';
  }

  if (status === 'failed') {
    return '发送失败';
  }

  if (status === 'generating') {
    return '生成中';
  }

  return status;
}

function formatMessageTime(value: string) {
  return new Intl.DateTimeFormat('zh-CN', {
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  }).format(new Date(value));
}
