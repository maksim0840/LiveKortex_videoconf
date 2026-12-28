import { NextRequest, NextResponse } from 'next/server';
import { getJoinToken } from '@/lib/server/conference-join';
import { isSameOriginMutation } from '@/lib/server/request-origin';

const headers = { 'Cache-Control': 'no-store' };

export async function POST(request: NextRequest) {
  if (!isSameOriginMutation(request))
    return NextResponse.json(
      { detail: 'Недопустимый источник запроса.' },
      { status: 403, headers },
    );
  let body;
  try {
    body = await request.json();
  } catch {
    return NextResponse.json({ detail: 'Некорректный запрос.' }, { status: 400, headers });
  }
  if (
    !body ||
    typeof body !== 'object' ||
    Array.isArray(body) ||
    Object.keys(body).some((key) => key !== 'short_id')
  )
    return NextResponse.json(
      { detail: 'Ожидается short_id конференции.' },
      { status: 422, headers },
    );
  return getJoinToken(request, typeof body.short_id === 'string' ? body.short_id : null);
}
