import { Link } from '@tanstack/react-router';
import type { PropsWithChildren } from 'react';

type AuthShellProps = PropsWithChildren<{
  title: string;
  description: string;
  footer: {
    hint: string;
    label: string;
    to: '/login' | '/register';
  };
}>;

export function AuthShell({ children, description, footer, title }: AuthShellProps) {
  return (
    <main className="relative min-h-screen overflow-hidden bg-[radial-gradient(circle_at_top,_rgba(245,123,70,0.18),_transparent_35%),radial-gradient(circle_at_bottom_right,_rgba(55,152,119,0.14),_transparent_32%)] px-6 py-10">
      <div className="mx-auto grid min-h-[calc(100vh-5rem)] max-w-6xl gap-10 lg:grid-cols-[1.1fr_0.9fr]">
        <section className="flex flex-col justify-between rounded-[2rem] border border-white/60 bg-white/72 p-8 shadow-[0_20px_60px_rgba(42,57,43,0.08)] backdrop-blur xl:p-10">
          <div>
            <div className="inline-flex rounded-full bg-secondary px-3 py-1 text-xs font-semibold uppercase tracking-[0.24em] text-secondary-foreground">
              EchoAgent Workbench
            </div>
            <h1 className="mt-6 max-w-xl text-4xl font-semibold tracking-[-0.04em] text-foreground sm:text-5xl">
              让消息同步、自动回复和人工接管在同一工作台完成。
            </h1>
            <p className="mt-5 max-w-xl text-base leading-8 text-muted-foreground sm:text-lg">
              使用 email 登录后，你可以查看会话、观察自动回复流式生成，并在需要时切换到人工模式直接发送回复。
            </p>
          </div>

          <div className="grid gap-4 sm:grid-cols-3">
            {[
              ['统一会话面板', '按最近活跃排序浏览会话和消息上下文。'],
              ['流式自动回复', '实时查看模型生成中的回复片段和任务状态。'],
              ['人工即时接管', '在自动/人工模式之间切换，并保留完整审计轨迹。'],
            ].map(([heading, body]) => (
              <article className="rounded-3xl border bg-background/80 p-5" key={heading}>
                <h2 className="text-sm font-semibold uppercase tracking-[0.22em] text-foreground/78">
                  {heading}
                </h2>
                <p className="mt-3 text-sm leading-7 text-muted-foreground">{body}</p>
              </article>
            ))}
          </div>
        </section>

        <section className="flex items-center justify-center">
          <div className="w-full max-w-md rounded-[2rem] border bg-card/96 p-8 shadow-[0_18px_50px_rgba(36,51,43,0.12)] sm:p-10">
            <div>
              <h2 className="text-3xl font-semibold tracking-[-0.03em] text-foreground">{title}</h2>
              <p className="mt-3 text-sm leading-7 text-muted-foreground">{description}</p>
            </div>

            <div className="mt-8">{children}</div>

            <p className="mt-6 text-sm text-muted-foreground">
              {footer.hint}{' '}
              <Link className="font-semibold text-primary transition hover:opacity-85" to={footer.to}>
                {footer.label}
              </Link>
            </p>
          </div>
        </section>
      </div>
    </main>
  );
}
