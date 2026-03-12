import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { ThemeProvider, useTheme } from '@/lib/theme';

function mockMatchMedia(matches: boolean) {
  Object.defineProperty(window, 'matchMedia', {
    writable: true,
    value: vi.fn().mockImplementation(() => ({
      matches,
      media: '(prefers-color-scheme: dark)',
      onchange: null,
      addListener: vi.fn(),
      removeListener: vi.fn(),
      addEventListener: vi.fn(),
      removeEventListener: vi.fn(),
      dispatchEvent: vi.fn(),
    })),
  });
}

function ThemeHarness() {
  const { mode, resolvedTheme, setMode } = useTheme();

  return (
    <div>
      <div>mode:{mode}</div>
      <div>resolved:{resolvedTheme}</div>
      <button onClick={() => setMode('light')} type="button">
        light
      </button>
      <button onClick={() => setMode('dark')} type="button">
        dark
      </button>
      <button onClick={() => setMode('system')} type="button">
        system
      </button>
    </div>
  );
}

describe('theme', () => {
  afterEach(() => {
    document.documentElement.classList.remove('dark');
    document.documentElement.removeAttribute('data-theme');
  });

  it('uses stored theme preference when available', () => {
    window.localStorage.setItem('echoagent.theme', 'dark');
    mockMatchMedia(false);

    render(
      <ThemeProvider>
        <ThemeHarness />
      </ThemeProvider>
    );

    expect(screen.getByText('mode:dark')).toBeVisible();
    expect(screen.getByText('resolved:dark')).toBeVisible();
    expect(document.documentElement.classList.contains('dark')).toBe(true);
  });

  it('persists manual theme and clears storage in system mode', async () => {
    const user = userEvent.setup();
    mockMatchMedia(false);

    render(
      <ThemeProvider>
        <ThemeHarness />
      </ThemeProvider>
    );

    await user.click(screen.getByRole('button', { name: 'dark' }));
    expect(window.localStorage.getItem('echoagent.theme')).toBe('dark');
    expect(document.documentElement.classList.contains('dark')).toBe(true);

    await user.click(screen.getByRole('button', { name: 'system' }));
    expect(window.localStorage.getItem('echoagent.theme')).toBeNull();
    expect(document.documentElement.classList.contains('dark')).toBe(false);
    expect(screen.getByText('mode:system')).toBeVisible();
  });
});
