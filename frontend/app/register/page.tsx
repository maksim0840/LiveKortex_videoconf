import type { Metadata } from 'next';
import { AuthForm } from '@/lib/AuthForm';

export const metadata: Metadata = {
  title: 'Регистрация | LiveKit Meet',
};

export default function RegisterPage() {
  return <AuthForm key="register" mode="register" />;
}
