import { redirect } from 'next/navigation';
import { cookies } from 'next/headers';
import type { ReactNode } from 'react';
import { authSessions, AuthError, SESSION_COOKIE } from '@/lib/server/auth-session';
import { ProfileGuard } from '@/lib/ProfileGuard';

export default async function ProfileLayout({ children }: { children: ReactNode }) {
  const cookieStore = await cookies();
  try {
    await authSessions.ensureUser(cookieStore.get(SESSION_COOKIE)?.value ?? '');
  } catch (error) {
    if (error instanceof AuthError && error.status === 401) redirect('/register');
  }
  return <ProfileGuard>{children}</ProfileGuard>;
}
