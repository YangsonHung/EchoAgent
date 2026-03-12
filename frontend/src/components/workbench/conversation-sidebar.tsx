import { Link } from '@tanstack/react-router';
import type { ConversationRead, UserRead } from '@/lib/api/generated/models';
import type { ReplyMode } from '@/lib/api/sdk';
import { Button } from '../ui/button';

type ConversationSidebarProps = {
  conversations: ConversationRead[];
  currentMode: ReplyMode;
  isSwitchingMode?: boolean;
  canSimulateSend?: boolean;
  isSimulateSendDisabled?: boolean;
  isSimulatingSend?: boolean;
  simulateError?: string | null;
  simulateHint?: string | null;
  selectedConversationId?: string;
  user: UserRead | null;
  onSignOut: () => Promise<void> | void;
  onSimulateSend: () => Promise<void> | void;
  onToggleMode: (nextMode: ReplyMode) => Promise<void> | void;
};

export function ConversationSidebar({
  canSimulateSend = false,
  conversations,
  currentMode,
  isSimulateSendDisabled = false,
  isSimulatingSend = false,
  isSwitchingMode = false,
  onSimulateSend,
  onSignOut,
  simulateError,
  simulateHint,
  onToggleMode,
  selectedConversationId,
  user,
}: ConversationSidebarProps) {
  const displayName = user?.full_name || user?.email?.split('@')[0] || '工作台用户';

  return (
    <aside className="flex h-full min-h-[64vh] flex-col overflow-hidden rounded-[1.2rem] border border-border/70 bg-card/88 p-3 backdrop-blur-sm">
      <div className="rounded-2xl border border-border/80 bg-background/70 p-3">
        <div className="text-[11px] font-semibold uppercase tracking-[0.22em] text-muted-foreground">
          EchoAgent
        </div>
        <div className="mt-2 text-lg font-semibold text-foreground">{displayName}</div>
        <div className="mt-1 truncate text-xs text-muted-foreground">{user?.email}</div>
      </div>

      <nav className="mt-3 grid grid-cols-2 gap-2">
        <Link
          activeOptions={{ exact: true }}
          activeProps={{ className: 'border-primary/40 bg-primary/15 text-primary' }}
          className="flex items-center justify-center rounded-xl border border-border/80 bg-background/70 px-3 py-2 text-xs font-semibold text-muted-foreground transition hover:border-primary/30 hover:text-foreground"
          to="/app"
        >
          工作台
        </Link>
        <Link
          activeOptions={{ exact: true }}
          activeProps={{ className: 'border-primary/40 bg-primary/15 text-primary' }}
          className="flex items-center justify-center rounded-xl border border-border/80 bg-background/70 px-3 py-2 text-xs font-semibold text-muted-foreground transition hover:border-primary/30 hover:text-foreground"
          to="/app/settings"
        >
          Agent 设置
        </Link>
      </nav>

      <div className="mt-3 rounded-2xl border border-border/80 bg-background/65 p-3">
        <div className="text-[11px] font-semibold uppercase tracking-[0.22em] text-muted-foreground">
          回复模式
        </div>
        <div className="mt-3 grid grid-cols-2 gap-2">
          <Button
            disabled={isSwitchingMode}
            onClick={() => {
              void onToggleMode('automatic');
            }}
            size="sm"
            variant={currentMode === 'automatic' ? 'primary' : 'outline'}
          >
            自动
          </Button>
          <Button
            disabled={isSwitchingMode}
            onClick={() => {
              void onToggleMode('manual');
            }}
            size="sm"
            variant={currentMode === 'manual' ? 'primary' : 'outline'}
          >
            人工
          </Button>
        </div>
        <p className="mt-2 text-xs leading-5 text-muted-foreground">
          {currentMode === 'automatic'
            ? '自动模式下将优先触发模型回复并持续监听会话流。'
            : '人工模式下你可在会话面板手动发送回复。'}
        </p>
      </div>

      {canSimulateSend ? (
        <div className="mt-3 rounded-2xl border border-border/80 bg-background/65 p-3">
          <div className="text-[11px] font-semibold uppercase tracking-[0.22em] text-muted-foreground">
            调试工具
          </div>
          <Button
            className="mt-3 w-full"
            disabled={isSimulatingSend || isSimulateSendDisabled}
            onClick={() => {
              void onSimulateSend();
            }}
            size="sm"
            variant="outline"
          >
            {isSimulatingSend ? '模拟发送中...' : '模拟发送'}
          </Button>
          <p className="mt-2 text-xs leading-5 text-muted-foreground">
            每次点击都会模拟一条“对方来消息”，并触发自动回复流程（最多 10 次）。
          </p>
          {simulateHint ? (
            <div className="mt-2 rounded-lg border border-primary/35 bg-primary/10 px-3 py-2 text-xs text-foreground">
              {simulateHint}
            </div>
          ) : null}
          {simulateError ? (
            <div className="mt-2 rounded-lg border border-destructive/30 bg-destructive/10 px-3 py-2 text-xs text-destructive">
              {simulateError}
            </div>
          ) : null}
        </div>
      ) : null}

      <div className="mt-3 min-h-0 flex-1 overflow-y-auto rounded-2xl border border-border/80 bg-background/55 p-3">
        <div className="text-[11px] font-semibold uppercase tracking-[0.22em] text-muted-foreground">
          会话列表
        </div>
        {conversations.length === 0 ? (
          <div className="mt-3 rounded-xl border border-dashed border-border/80 bg-background/70 px-3 py-4 text-xs leading-6 text-muted-foreground">
            暂未收到会话消息。系统已就绪，正在等待第三方推送首条消息。
          </div>
        ) : (
          <div className="mt-3 space-y-2">
            {conversations.map((conversation) => (
              <Link
                activeProps={{ className: 'border-primary/40 bg-primary/15 text-foreground' }}
                className={`block rounded-xl border border-border/80 bg-background/70 px-3 py-3 transition hover:border-primary/30 hover:bg-primary/10 ${
                  selectedConversationId === conversation.id
                    ? 'border-primary/40 bg-primary/15'
                    : ''
                }`}
                key={conversation.id}
                params={{ conversationId: conversation.id }}
                to="/app/conversations/$conversationId"
              >
                <div className="flex items-center justify-between gap-2">
                  <div className="truncate text-sm font-semibold text-foreground">
                    {conversation.title || `会话 ${conversation.remote_conversation_id.slice(0, 8)}`}
                  </div>
                  <span className="rounded-full bg-secondary px-2 py-0.5 text-[10px] uppercase tracking-[0.16em] text-secondary-foreground">
                    {conversation.platform}
                  </span>
                </div>
                <div className="mt-1 text-xs text-muted-foreground">
                  最近活跃：{formatRecentTime(conversation.last_message_at)}
                </div>
              </Link>
            ))}
          </div>
        )}
      </div>

      <div className="mt-3 flex items-center justify-between border-t border-border/70 pt-3">
        <Button onClick={() => void onSignOut()} size="sm" variant="ghost">
          退出登录
        </Button>
      </div>
    </aside>
  );
}

function formatRecentTime(value: string) {
  return new Intl.DateTimeFormat('zh-CN', {
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  }).format(new Date(value));
}
