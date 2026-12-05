import { NextResponse } from 'next/server';

export async function GET() {
  return NextResponse.json(
    { detail: 'Recording authorization is not implemented' },
    {
      status: 501,
      headers: { 'Cache-Control': 'no-store' },
    },
  );
}
