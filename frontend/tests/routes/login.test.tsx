import type { ReactNode } from 'react';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { LoginPage } from '@/routes/login';

const navigateMock = vi.fn();
const mutateMock = vi.fn();
const invalidateQueriesMock = vi.fn();
const signInMock = vi.fn();

vi.mock('@tanstack/react-router', () => ({
  Link: ({ children, to, ...props }: { children: ReactNode; to: string }) => (
    <a href={to} {...props}>
      {children}
    </a>
  ),
  createFileRoute: () => (options: object) => ({
    ...options,
    useSearch: () => ({}),
  }),
  redirect: vi.fn(),
  useNavigate: () => navigateMock,
}));

vi.mock('@tanstack/react-query', () => ({
  useMutation: () => ({
    isPending: false,
    mutate: mutateMock,
  }),
  useQueryClient: () => ({
    invalidateQueries: invalidateQueriesMock,
  }),
}));

vi.mock('@/lib/auth', () => ({
  useAuth: () => ({
    signIn: signInMock,
  }),
}));

vi.mock('@/lib/api/errors', () => ({
  getApiErrorMessage: () => 'error',
}));

vi.mock('@/lib/api/sdk', () => ({
  loginWithPassword: vi.fn(),
  queryKeys: {
    currentUser: ['currentUser'],
  },
}));

vi.mock('@/lib/session', () => ({
  hasAccessToken: () => false,
}));

describe('LoginPage', () => {
  it('支持切换密码显示状态且保持当前输入值', async () => {
    const user = userEvent.setup();

    render(<LoginPage />);

    const passwordInput = screen.getByLabelText('密码');
    expect(passwordInput).toHaveAttribute('type', 'password');
    expect(passwordInput).toHaveValue('EchoAgent8');

    await user.click(screen.getByRole('button', { name: '显示密码' }));

    expect(passwordInput).toHaveAttribute('type', 'text');
    expect(passwordInput).toHaveValue('EchoAgent8');

    await user.click(screen.getByRole('button', { name: '隐藏密码' }));

    expect(passwordInput).toHaveAttribute('type', 'password');
    expect(passwordInput).toHaveValue('EchoAgent8');
  });
});
