import { useEffect, useRef, useState } from 'react';
import type { ConversationRead, MessageRead } from '@/lib/api/generated/models';
import type { StreamConnectionState, StreamDraft } from '@/lib/sse';
import { Button } from '../ui/button';

type ConversationPanelProps = {
  conversation: ConversationRead | null;
  emptyStateMode?: 'automatic' | 'manual';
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
  'w-full rounded-2xl border border-border/80 bg-background/80 px-4 py-3 text-sm leading-7 text-foreground outline-none transition focus:border-primary/60 focus:ring-2 focus:ring-primary/20';

export function ConversationPanel({
  conversation,
  emptyStateMode = 'automatic',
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
  const messagesViewportRef = useRef<HTMLDivElement | null>(null);
  const latestMessageId = messages.at(-1)?.id;
  const latestStreamDraft = streamDrafts.at(-1);

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const content = draft.trim();

    if (!content || isComposerDisabled || isSubmitting) {
      return;
    }

    await onSubmitMessage(content);
    setDraft('');
  }

  useEffect(() => {
    const viewport = messagesViewportRef.current;
    if (!viewport) {
      return;
    }

    viewport.scrollTop = viewport.scrollHeight;
  }, [
    conversation?.id,
    latestMessageId,
    messages.length,
    latestStreamDraft?.id,
    latestStreamDraft?.status,
    latestStreamDraft?.content,
    streamDrafts.length,
  ]);

  if (!conversation) {
    return (
      <section className="flex h-full min-h-0 flex-col overflow-hidden rounded-[1.2rem] border border-border/70 bg-card/88">
        <header className="border-b border-border/70 px-5 py-4 sm:px-6">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div>
              <div className="text-xs font-semibold uppercase tracking-[0.22em] text-muted-foreground">
                EchoAgent Chat
              </div>
              <h2 className="mt-2 text-2xl font-semibold tracking-[-0.02em] text-foreground">
                会话准备中
              </h2>
              <p className="mt-2 max-w-2xl text-sm leading-6 text-muted-foreground">
                账号与 Agent 策略已就绪。当前正在等待第三方发送首条消息，收到后会自动创建会话并展示在这里。
              </p>
            </div>
            <div className="rounded-full border border-primary/35 bg-primary/10 px-3 py-1 text-xs font-semibold text-primary">
              状态：{streamStateLabel[streamState]}
            </div>
          </div>
        </header>

        <div className="min-h-0 flex-1 overflow-y-auto px-5 py-6 sm:px-6">
          <div className="mx-auto flex max-w-3xl flex-col gap-3">
            <article className="max-w-[85%] rounded-3xl border border-border/80 bg-background/85 px-4 py-3 shadow-sm">
              <div className="text-[11px] font-semibold uppercase tracking-[0.18em] text-muted-foreground">
                系统
              </div>
              <p className="mt-2 text-sm leading-7 text-foreground">
                已连接到工作台，消息管道处于待命状态。
              </p>
            </article>
            <article className="ml-auto max-w-[85%] rounded-3xl border border-primary/25 bg-primary/10 px-4 py-3">
              <div className="text-[11px] font-semibold uppercase tracking-[0.18em] text-primary">
                平台同步
              </div>
              <p className="mt-2 text-sm leading-7 text-foreground">{waitingHintByStreamState(streamState)}</p>
            </article>
            <div className="rounded-2xl border border-dashed border-border/80 bg-background/70 px-4 py-3 text-sm leading-6 text-muted-foreground">
              你可以先在左侧切换自动/人工模式，或进入 Agent 设置优化人设与默认模型。
            </div>
          </div>
        </div>

        <div className="space-y-3 border-t border-border/70 px-5 py-4 sm:px-6">
          <div className="rounded-2xl border border-border/80 bg-background/80 px-4 py-3 text-sm text-muted-foreground">
            当前模式：
            <span className="ml-2 font-semibold text-foreground">
              {emptyStateMode === 'automatic' ? '自动回复' : '人工接管'}
            </span>
            。首条消息到达前，发送输入框将保持只读。
          </div>
          <form className="flex flex-col gap-3 md:flex-row">
            <textarea
              className={`${textareaClassName} min-h-24 flex-1 resize-none`}
              disabled
              placeholder="当前没有可回复的会话，正在等待首条消息..."
              value=""
            />
            <div className="flex md:w-36 md:items-end">
              <Button className="w-full" disabled type="button">
                等待会话创建
              </Button>
            </div>
          </form>
        </div>
      </section>
    );
  }

  return (
    <section className="flex h-full min-h-0 flex-col overflow-hidden rounded-[1.2rem] border border-border/70 bg-card/90">
      <header className="border-b border-border/70 px-5 py-4 sm:px-6">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <h2 className="text-2xl font-semibold tracking-[-0.03em] text-foreground">
              {conversation.title || `会话 ${conversation.remote_conversation_id.slice(0, 8)}`}
            </h2>
            <p className="mt-2 text-sm text-muted-foreground">
              平台 {conversation.platform} · 最近同步 {formatMessageTime(conversation.last_message_at)}
            </p>
          </div>
          <div className="rounded-full border border-border/80 bg-secondary/70 px-3 py-1.5 text-xs font-semibold uppercase tracking-[0.2em] text-secondary-foreground">
            流状态：{streamStateLabel[streamState]}
          </div>
        </div>
      </header>

      <div className="min-h-0 flex-1 space-y-4 overflow-y-auto px-5 py-5 sm:px-6" ref={messagesViewportRef}>
        {messages.map((message) => (
          <article
            className={`max-w-[82%] rounded-3xl px-4 py-3 shadow-sm ${
              message.role === 'assistant'
                ? 'ml-auto bg-primary text-primary-foreground'
                : 'border border-border/70 bg-background text-foreground'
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

      <div className="space-y-3 border-t border-border/70 px-5 py-4 sm:px-6">
        {isComposerDisabled ? (
          <div className="rounded-2xl border border-primary/35 bg-primary/10 px-4 py-3 text-sm text-foreground">
            自动回复已开启，人工输入框已锁定。若要接管，请先在侧栏或设置页切换到人工模式。
          </div>
        ) : null}
        {streamError ? (
          <div className="rounded-2xl border border-destructive/30 bg-destructive/10 px-4 py-3 text-sm text-destructive">
            {streamError}
          </div>
        ) : null}
        {errorMessage ? (
          <div className="rounded-2xl border border-destructive/30 bg-destructive/10 px-4 py-3 text-sm text-destructive">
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
  idle: '等待消息',
  connecting: '连接中',
  connected: '在线',
  reconnecting: '重连中',
  error: '连接失败',
};

function waitingHintByStreamState(state: StreamConnectionState) {
  if (state === 'connected') {
    return '监听通道已连接，正在等待第三方发送首条消息。';
  }

  if (state === 'connecting' || state === 'reconnecting') {
    return '正在建立消息监听连接，连接成功后将自动接收消息。';
  }

  if (state === 'error') {
    return '消息通道出现异常，系统会自动重试连接。';
  }

  return '系统正在等待第三方调用接口推送消息。';
}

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
