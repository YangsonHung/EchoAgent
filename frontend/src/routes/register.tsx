import { useMutation } from '@tanstack/react-query';
import { createFileRoute, redirect, useNavigate } from '@tanstack/react-router';
import { useState } from 'react';
import { AuthShell } from '@/components/auth-shell';
import { Button } from '@/components/ui/button';
import { getApiErrorMessage } from '@/lib/api/errors';
import { loginWithPassword, registerUser } from '@/lib/api/sdk';
import { useAuth } from '@/lib/auth';
import { hasAccessToken } from '@/lib/session';

export const Route = createFileRoute('/register')({
  beforeLoad: () => {
    if (hasAccessToken()) {
      throw redirect({ to: '/app' });
    }
  },
  component: RegisterPage,
});

function RegisterPage() {
  const navigate = useNavigate();
  const { signIn } = useAuth();
  const [formValue, setFormValue] = useState({
    email: '',
    password: '',
    fullName: '',
  });
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const registerMutation = useMutation({
    mutationFn: async () => {
      await registerUser({
        email: formValue.email,
        password: formValue.password,
        full_name: formValue.fullName.trim() || undefined,
      });
      const session = await loginWithPassword(formValue.email, formValue.password);
      await signIn(session.access_token);
    },
    onSuccess: async () => {
      await navigate({ to: '/app', replace: true });
    },
    onError: (error) => {
      setErrorMessage(getApiErrorMessage(error));
    },
  });

  return (
    <AuthShell
      description="创建一个邮箱账号，用于管理 Agent 设置、同步会话和自动回复任务。"
      footer={{
        hint: '已经有账号了？',
        label: '直接登录',
        to: '/login',
      }}
      title="创建工作台账号"
    >
      <form
        className="space-y-5"
        onSubmit={(event) => {
          event.preventDefault();
          setErrorMessage(null);
          registerMutation.mutate();
        }}
      >
        <label className="block">
          <span className="text-sm font-medium text-foreground">显示名称</span>
          <input
            className="mt-2 w-full rounded-2xl border bg-background px-4 py-3 text-sm outline-none transition focus:border-primary/60 focus:ring-2 focus:ring-primary/20"
            onChange={(event) => {
              setFormValue((current) => ({
                ...current,
                fullName: event.target.value,
              }));
            }}
            placeholder="例如：销售一组"
            value={formValue.fullName}
          />
        </label>
        <label className="block">
          <span className="text-sm font-medium text-foreground">邮箱</span>
          <input
            className="mt-2 w-full rounded-2xl border bg-background px-4 py-3 text-sm outline-none transition focus:border-primary/60 focus:ring-2 focus:ring-primary/20"
            onChange={(event) => {
              setFormValue((current) => ({
                ...current,
                email: event.target.value,
              }));
            }}
            placeholder="you@example.com"
            type="email"
            value={formValue.email}
          />
        </label>
        <label className="block">
          <span className="text-sm font-medium text-foreground">密码</span>
          <input
            className="mt-2 w-full rounded-2xl border bg-background px-4 py-3 text-sm outline-none transition focus:border-primary/60 focus:ring-2 focus:ring-primary/20"
            onChange={(event) => {
              setFormValue((current) => ({
                ...current,
                password: event.target.value,
              }));
            }}
            placeholder="至少 8 位，包含大小写字母和数字"
            type="password"
            value={formValue.password}
          />
        </label>
        {errorMessage ? (
          <div className="rounded-2xl border border-destructive/25 bg-destructive/10 px-4 py-3 text-sm text-destructive">
            {errorMessage}
          </div>
        ) : null}
        <Button className="w-full" disabled={registerMutation.isPending} type="submit">
          {registerMutation.isPending ? '创建中...' : '注册并进入工作台'}
        </Button>
      </form>
    </AuthShell>
  );
}
