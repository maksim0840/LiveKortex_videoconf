import { PageClientImpl } from './PageClientImpl';
import { isVideoCodec } from '@/lib/types';

export default async function Page({
  params,
  searchParams,
}: {
  params: Promise<{ roomName: string }>;
  searchParams: Promise<{ hq?: string; codec?: string; singlePC?: string }>;
}) {
  const { roomName } = await params;
  const options = await searchParams;
  return (
    <PageClientImpl
      key={roomName}
      roomName={roomName}
      hq={options.hq === 'true'}
      codec={
        typeof options.codec === 'string' && isVideoCodec(options.codec) ? options.codec : 'vp9'
      }
      singlePeerConnection={options.singlePC !== 'false'}
    />
  );
}
