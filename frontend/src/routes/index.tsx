import { createFileRoute, redirect } from '@tanstack/react-router';
import { hasAccessToken } from '@/lib/session';

export const Route = createFileRoute('/')({
  beforeLoad: () => {
    throw redirect({
      to: hasAccessToken() ? '/app' : '/login',
      replace: true,
    });
  },
  component: () => null,
});
