import type { Metadata } from 'next';
import { AuthForm } from '@/lib/AuthForm';

export const metadata: Metadata = {
  title: 'Вход | LiveKit Meet',
};

export default async function LoginPage({
  searchParams,
}: {
  searchParams: Promise<{ registered?: string }>;
}) {
  const { registered } = await searchParams;
  return <AuthForm key="login" mode="login" registered={registered === '1'} />;
}
