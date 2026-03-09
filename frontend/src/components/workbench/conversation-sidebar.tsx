import { Link } from '@tanstack/react-router';
import type { ConversationRead, UserRead } from '@/lib/api/generated/models';
import type { ReplyMode } from '@/lib/api/sdk';
import { Button } from '../ui/button';

type ConversationSidebarProps = {
  conversations: ConversationRead[];
  currentMode: ReplyMode;
  isSwitchingMode?: boolean;
  selectedConversationId?: string;
  user: UserRead | null;
  onSignOut: () => Promise<void> | void;
  onToggleMode: (nextMode: ReplyMode) => Promise<void> | void;
};

export function ConversationSidebar({
  conversations,
  currentMode,
  isSwitchingMode = false,
  onSignOut,
  onToggleMode,
  selectedConversationId,
  user,
}: ConversationSidebarProps) {
  const displayName = user?.full_name || user?.email?.split('@')[0] || '工作台用户';

  return (
    <aside className="flex h-full flex-col rounded-[2rem] border bg-card/92 p-4 shadow-[0_12px_40px_rgba(41,61,49,0.08)]">
      <div className="rounded-[1.6rem] bg-secondary/70 p-4">
        <div className="text-xs font-semibold uppercase tracking-[0.24em] text-secondary-foreground">
          当前账号
        </div>
        <div className="mt-3 text-lg font-semibold text-foreground">{displayName}</div>
        <div className="mt-1 text-sm text-muted-foreground">{user?.email}</div>
      </div>

      <div className="mt-4 rounded-[1.6rem] border bg-background/80 p-4">
        <div className="text-xs font-semibold uppercase tracking-[0.24em] text-muted-foreground">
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
        <p className="mt-3 text-xs leading-6 text-muted-foreground">
          自动模式下会持续监听会话流；人工模式下可直接在面板发送回复。
        </p>
      </div>

      <nav className="mt-4 space-y-2 overflow-y-auto">
        <Link
          activeProps={{ className: 'border-primary/30 bg-primary/10 text-primary' }}
          className="flex items-center justify-between rounded-2xl border px-4 py-3 text-sm text-muted-foreground transition hover:border-primary/20 hover:text-foreground"
          to="/app/settings"
        >
          <span>Agent 设置</span>
          <span className="text-xs">配置人设 / 模型</span>
        </Link>

        {conversations.map((conversation) => (
          <Link
            activeProps={{ className: 'border-primary/30 bg-primary/10 text-foreground' }}
            className={`block rounded-2xl border px-4 py-3 transition hover:border-primary/20 hover:bg-primary/5 ${
              selectedConversationId === conversation.id ? 'border-primary/30 bg-primary/10' : ''
            }`}
            key={conversation.id}
            params={{ conversationId: conversation.id }}
            to="/app/conversations/$conversationId"
          >
            <div className="flex items-center justify-between gap-3">
              <div className="truncate text-sm font-semibold text-foreground">
                {conversation.title || `会话 ${conversation.remote_conversation_id.slice(0, 8)}`}
              </div>
              <span className="rounded-full bg-secondary px-2 py-1 text-[10px] uppercase tracking-[0.18em] text-secondary-foreground">
                {conversation.platform}
              </span>
            </div>
            <div className="mt-2 text-xs text-muted-foreground">
              最近活跃：{formatRecentTime(conversation.last_message_at)}
            </div>
          </Link>
        ))}
      </nav>

      <div className="mt-4 flex items-center justify-between border-t pt-4">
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
