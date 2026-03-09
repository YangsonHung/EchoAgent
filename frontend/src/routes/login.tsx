import { useMutation, useQueryClient } from '@tanstack/react-query';
import { createFileRoute, redirect, useNavigate } from '@tanstack/react-router';
import { useState } from 'react';
import { AuthShell } from '@/components/auth-shell';
import { Button } from '@/components/ui/button';
import { getApiErrorMessage } from '@/lib/api/errors';
import { loginWithPassword, queryKeys } from '@/lib/api/sdk';
import { useAuth } from '@/lib/auth';
import { hasAccessToken } from '@/lib/session';

type AuthSearch = {
  redirectTo?: string;
};

export const Route = createFileRoute('/login')({
  validateSearch: (search): AuthSearch => ({
    redirectTo: typeof search.redirectTo === 'string' ? search.redirectTo : undefined,
  }),
  beforeLoad: () => {
    if (hasAccessToken()) {
      throw redirect({ to: '/app' });
    }
  },
  component: LoginPage,
});

function LoginPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { signIn } = useAuth();
  const search = Route.useSearch();
  const [email, setEmail] = useState('demo@echoagent.ai');
  const [password, setPassword] = useState('EchoAgent8');
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const loginMutation = useMutation({
    mutationFn: async () => loginWithPassword(email, password),
    onSuccess: async (response) => {
      await signIn(response.access_token);
      await queryClient.invalidateQueries({ queryKey: queryKeys.currentUser });

      if (search.redirectTo) {
        window.location.replace(search.redirectTo);
        return;
      }

      await navigate({ to: '/app', replace: true });
    },
    onError: (error) => {
      setErrorMessage(getApiErrorMessage(error));
    },
  });

  return (
    <AuthShell
      description="使用邮箱和密码进入 EchoAgent 工作台，查看同步会话并管理自动回复模式。"
      footer={{
        hint: '还没有账号？',
        label: '立即注册',
        to: '/register',
      }}
      title="登录到工作台"
    >
      <form
        className="space-y-5"
        onSubmit={(event) => {
          event.preventDefault();
          setErrorMessage(null);
          loginMutation.mutate();
        }}
      >
        <label className="block">
          <span className="text-sm font-medium text-foreground">邮箱</span>
          <input
            className="mt-2 w-full rounded-2xl border bg-background px-4 py-3 text-sm outline-none transition focus:border-primary/60 focus:ring-2 focus:ring-primary/20"
            onChange={(event) => {
              setEmail(event.target.value);
            }}
            placeholder="you@example.com"
            type="email"
            value={email}
          />
        </label>
        <label className="block">
          <span className="text-sm font-medium text-foreground">密码</span>
          <input
            className="mt-2 w-full rounded-2xl border bg-background px-4 py-3 text-sm outline-none transition focus:border-primary/60 focus:ring-2 focus:ring-primary/20"
            onChange={(event) => {
              setPassword(event.target.value);
            }}
            placeholder="至少 8 位，包含大小写字母和数字"
            type="password"
            value={password}
          />
        </label>
        {errorMessage ? (
          <div className="rounded-2xl border border-destructive/25 bg-destructive/10 px-4 py-3 text-sm text-destructive">
            {errorMessage}
          </div>
        ) : null}
        <Button className="w-full" disabled={loginMutation.isPending} type="submit">
          {loginMutation.isPending ? '登录中...' : '登录'}
        </Button>
      </form>
    </AuthShell>
  );
}
