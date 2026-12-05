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
  return getJoinToken(request, typeof body?.room_name === 'string' ? body.room_name : null);
}
