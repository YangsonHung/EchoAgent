import type { ReactNode } from 'react';
import { render, screen } from '@testing-library/react';
import { ConversationSidebar } from '@/components/workbench/conversation-sidebar';
import type { ConversationRead, UserRead } from '@/lib/api/generated/models';

vi.mock('@tanstack/react-router', () => ({
  Link: ({
    children,
    to,
    activeOptions: _activeOptions,
    activeProps: _activeProps,
    params: _params,
    ...props
  }: {
    children: ReactNode;
    to: string;
    activeOptions?: unknown;
    activeProps?: unknown;
    params?: unknown;
  }) => (
    <a href={to} {...props}>
      {children}
    </a>
  ),
}));

const user: UserRead = {
  id: 'user-1',
  email: 'design@example.com',
  full_name: 'Design User',
  is_active: true,
  is_superuser: false,
  is_verified: true,
};

const conversations: ConversationRead[] = [
  {
    id: 'conv-1',
    platform: 'wechat',
    remote_conversation_id: 'wx-001',
    title: '客户A',
    status: 'active',
    sync_mode: 'incremental',
    last_message_at: '2026-03-12T10:00:00.000Z',
  },
];

describe('ConversationSidebar', () => {
  it('shows workspace entry and waiting copy when conversation list is empty', () => {
    render(
      <ConversationSidebar
        conversations={[]}
        currentMode="automatic"
        onSignOut={() => undefined}
        onToggleMode={() => undefined}
        user={user}
      />
    );

    expect(screen.getByRole('link', { name: '工作台' })).toBeVisible();
    expect(screen.getByRole('link', { name: 'Agent 设置' })).toBeVisible();
    expect(screen.getByText('暂未收到会话消息。系统已就绪，正在等待第三方推送首条消息。')).toBeVisible();
  });

  it('renders conversation cards when list is available', () => {
    render(
      <ConversationSidebar
        conversations={conversations}
        currentMode="manual"
        onSignOut={() => undefined}
        onToggleMode={() => undefined}
        selectedConversationId="conv-1"
        user={user}
      />
    );

    expect(screen.getByText('客户A')).toBeVisible();
    expect(screen.getByText(/最近活跃：/)).toBeVisible();
  });
});
