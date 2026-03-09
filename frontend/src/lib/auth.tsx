import { useQuery, useQueryClient } from '@tanstack/react-query';
import { createContext, useContext, useEffect, type ReactNode } from 'react';
import { getCurrentUser, logoutCurrentUser, queryKeys } from './api/sdk';
import { clearAccessToken, setAccessToken, useAccessToken } from './session';

type AuthContextValue = {
  accessToken: string | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  user: Awaited<ReturnType<typeof getCurrentUser>> | null;
  signIn: (token: string) => Promise<void>;
  signOut: () => Promise<void>;
};

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient();
  const accessToken = useAccessToken();
  const userQuery = useQuery({
    queryKey: queryKeys.currentUser,
    queryFn: getCurrentUser,
    enabled: Boolean(accessToken),
    retry: false,
  });

  useEffect(() => {
    if (userQuery.error) {
      clearAccessToken();
    }
  }, [userQuery.error]);

  async function signIn(token: string) {
    setAccessToken(token);
    await queryClient.invalidateQueries({ queryKey: queryKeys.currentUser });
  }

  async function signOut() {
    try {
      await logoutCurrentUser();
    } catch {
      // 无论远端是否成功，前端都要释放本地会话。
    }

    clearAccessToken();
    queryClient.removeQueries({ queryKey: queryKeys.currentUser });
    queryClient.removeQueries({ queryKey: queryKeys.agentSettings });
    queryClient.removeQueries({ queryKey: queryKeys.conversations });
  }

  return (
    <AuthContext.Provider
      value={{
        accessToken,
        isAuthenticated: Boolean(accessToken && userQuery.data),
        isLoading: Boolean(accessToken) && userQuery.isLoading,
        user: userQuery.data ?? null,
        signIn,
        signOut,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);

  if (context === null) {
    throw new Error('useAuth must be used within AuthProvider');
  }

  return context;
}
