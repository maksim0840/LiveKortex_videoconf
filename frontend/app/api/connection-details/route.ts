import { NextRequest } from 'next/server';
import { getJoinToken } from '@/lib/server/conference-join';

export async function GET(request: NextRequest) {
  return getJoinToken(request, request.nextUrl.searchParams.get('roomName'));
}
