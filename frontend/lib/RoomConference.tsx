'use client';

import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { useRouter } from 'next/navigation';
import {
  LiveKitRoom,
  VideoConference,
  formatChatMessageLinks,
  useConnectionState,
} from '@livekit/components-react';
import {
  ExternalE2EEKeyProvider,
  ConnectionState,
  Room,
  VideoPresets,
  type RoomOptions,
  type VideoCodec,
} from 'livekit-client';
import type { ConnectionDetails } from './types';
import { useSetupE2EE } from './useSetupE2EE';
import { useLowCPUOptimizer } from './usePerfomanceOptimiser';
import { KeyboardShortcuts } from './KeyboardShortcuts';
import { SettingsMenu } from './SettingsMenu';
import { RecordingIndicator } from './RecordingIndicator';
import { DebugMode } from './Debug';
import { ConferenceLoading } from './ConferenceLoading';

export function RoomConference({
  details,
  hq,
  codec,
  singlePeerConnection,
  onFailure,
}: {
  details: ConnectionDetails;
  hq: boolean;
  codec: VideoCodec;
  singlePeerConnection: boolean;
  onFailure: () => void;
}) {
  const router = useRouter();
  const connected = useRef(false);
  const { worker, e2eePassphrase } = useSetupE2EE();
  const e2eeEnabled = !!(worker && e2eePassphrase);
  const keyProvider = useMemo(() => new ExternalE2EEKeyProvider(), []);
  const [encryptionReady, setEncryptionReady] = useState(false);
  const roomOptions = useMemo(
    (): RoomOptions => ({
      videoCaptureDefaults: { resolution: hq ? VideoPresets.h2160 : VideoPresets.h720 },
      publishDefaults: {
        dtx: false,
        videoSimulcastLayers: hq
          ? [VideoPresets.h1080, VideoPresets.h720]
          : [VideoPresets.h540, VideoPresets.h216],
        red: !e2eeEnabled,
        videoCodec: e2eeEnabled && (codec === 'vp9' || codec === 'av1') ? undefined : codec,
      },
      adaptiveStream: true,
      dynacast: true,
      singlePeerConnection,
      e2ee: e2eeEnabled && worker ? { keyProvider, worker } : undefined,
    }),
    [hq, codec, singlePeerConnection, e2eeEnabled, worker, keyProvider],
  );
  const room = useMemo(() => new Room(roomOptions), [roomOptions]);
  const connectionState = useConnectionState(room);
  const connecting = !connected.current && connectionState !== ConnectionState.Connected;

  useEffect(() => {
    if (!e2eeEnabled || !e2eePassphrase) return;
    let active = true;
    const setup = async () => {
      try {
        await keyProvider.setKey(e2eePassphrase);
        await room.setE2EEEnabled(true);
        if (active) setEncryptionReady(true);
      } catch {
        if (active) onFailure();
      }
    };
    void setup();
    return () => {
      active = false;
    };
  }, [e2eeEnabled, e2eePassphrase, keyProvider, room, onFailure]);

  const onConnected = useCallback(() => {
    connected.current = true;
  }, []);
  const onDisconnected = useCallback(() => {
    if (connected.current) router.push('/');
  }, [router]);
  useLowCPUOptimizer(room);

  return (
    <main data-lk-theme="default" style={{ height: '100%' }}>
      <LiveKitRoom
        className="lk-room-container"
        room={room}
        serverUrl={details.serverUrl}
        token={details.participantToken}
        connect={!e2eeEnabled || encryptionReady}
        audio={false}
        video={false}
        onConnected={onConnected}
        onDisconnected={onDisconnected}
        onError={onFailure}
        onEncryptionError={onFailure}
      >
        {connecting ? (
          <ConferenceLoading />
        ) : (
          <>
            <KeyboardShortcuts />
            <VideoConference
              chatMessageFormatter={formatChatMessageLinks}
              SettingsComponent={
                process.env.NEXT_PUBLIC_SHOW_SETTINGS_MENU === 'true' ? SettingsMenu : undefined
              }
            />
            <RecordingIndicator />
            <DebugMode />
          </>
        )}
      </LiveKitRoom>
    </main>
  );
}
