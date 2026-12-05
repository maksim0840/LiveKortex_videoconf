import type { NextRequest } from 'next/server';

export function isSameOriginMutation(request: NextRequest): boolean {
  const origin = request.headers.get('origin');
  const expectedOrigin = new URL(
    `${request.nextUrl.protocol}//${request.headers.get('host') ?? request.nextUrl.host}`,
  ).origin;
  return (
    request.headers.get('x-livekortex-request') === '1' && (!origin || origin === expectedOrigin)
  );
}
