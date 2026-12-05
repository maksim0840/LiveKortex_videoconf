import { createElement, type ReactNode } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { act, create, type ReactTestRenderer } from 'react-test-renderer';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { CreateConferenceButton } from './CreateConferenceButton';
import { PageClientImpl } from '../app/rooms/[roomName]/PageClientImpl';

const state = vi.hoisted(() => ({
  user: { email: 'user@example.com' } as { email: string } | null,
  loading: false,
  connectionState: 'disconnected',
  push: vi.fn(),
  prepare: vi.fn(),
  take: vi.fn(),
  reload: vi.fn(),
  prepareConference: vi.fn(),
  joinConference: vi.fn(),
  joinConferenceAsNewGuest: vi.fn(),
}));

vi.mock('next/navigation', () => ({ useRouter: () => ({ push: state.push }) }));
vi.mock('next/link', () => ({
  default: ({ children, href }: { children: ReactNode; href: string }) =>
    createElement('a', { href }, children),
}));
vi.mock('./AuthProvider', () => ({
  useAuth: () => ({ user: state.user, loading: state.loading, error: '', reload: state.reload }),
}));
vi.mock('./ConferenceProvider', () => ({
  useConference: () => ({ prepare: state.prepare, take: state.take }),
}));
vi.mock('./conference-client', () => ({
  prepareConference: state.prepareConference,
  joinConference: state.joinConference,
  joinConferenceAsNewGuest: state.joinConferenceAsNewGuest,
}));
vi.mock('@livekit/components-react', () => ({
  LiveKitRoom: ({ children }: { children: ReactNode }) => createElement('div', null, children),
  VideoConference: () => createElement('div', { 'data-conference': true }),
  formatChatMessageLinks: vi.fn(),
  useConnectionState: () => state.connectionState,
}));
vi.mock('livekit-client', () => ({
  Room: class {},
  ExternalE2EEKeyProvider: class {},
  VideoPresets: { h2160: {}, h720: {}, h1080: {}, h540: {}, h216: {} },
  ConnectionState: { Connected: 'connected' },
}));
vi.mock('./useSetupE2EE', () => ({ useSetupE2EE: () => ({}) }));
vi.mock('./usePerfomanceOptimiser', () => ({ useLowCPUOptimizer: () => {} }));
vi.mock('./KeyboardShortcuts', () => ({ KeyboardShortcuts: () => null }));
vi.mock('./SettingsMenu', () => ({ SettingsMenu: () => null }));
vi.mock('./RecordingIndicator', () => ({ RecordingIndicator: () => null }));
vi.mock('./Debug', () => ({ DebugMode: () => null }));
vi.mock('./LoginDialog', () => ({ LoginDialog: () => null }));

const details = {
  roomName: '1234567890',
  serverUrl: 'ws://localhost:7880',
  participantToken: 'signed-token',
  participantName: 'User',
};
const page = () => (
  <PageClientImpl roomName={details.roomName} hq={false} codec="vp9" singlePeerConnection />
);

function deferred<T>() {
  let resolve!: (value: T) => void;
  let reject!: (error: Error) => void;
  const promise = new Promise<T>((yes, no) => {
    resolve = yes;
    reject = no;
  });
  return { promise, resolve, reject };
}

let view: ReactTestRenderer;
beforeEach(() => {
  vi.resetAllMocks();
  state.user = { email: 'user@example.com' };
  state.loading = false;
  state.connectionState = 'disconnected';
});
afterEach(() => act(() => view?.unmount()));

describe('conference loading screens', () => {
  it('renders the initial guest room as loading before client effects run', () => {
    state.user = null;
    const markup = renderToStaticMarkup(page());
    expect(markup).toContain('role="status"');
    expect(markup).not.toContain('Укажите имя');
    expect(markup).not.toContain('На главную');
  });

  it('keeps the spinner after the API responds while navigation is still pending', async () => {
    const request = deferred<typeof details>();
    state.prepareConference.mockReturnValue(request.promise);
    act(() => {
      view = create(<CreateConferenceButton />);
    });
    act(() => view.root.findAllByType('button')[0].props.onClick());
    expect(view.root.findAllByProps({ role: 'status' })).toHaveLength(1);
    expect(view.root.findAllByType('button')).toHaveLength(0);
    await act(async () => request.resolve(details));
    expect(state.push).toHaveBeenCalledWith('/rooms/1234567890');
    expect(state.prepare).toHaveBeenCalledWith(details);
    expect(view.root.findAllByProps({ role: 'status' })).toHaveLength(1);
    expect(view.root.findAllByType('button')).toHaveLength(0);
  });

  it('restores creation controls and shows an error when preparation fails', async () => {
    const request = deferred<typeof details>();
    state.prepareConference.mockReturnValue(request.promise);
    act(() => {
      view = create(<CreateConferenceButton />);
    });
    act(() => view.root.findAllByType('button')[0].props.onClick());
    await act(async () => request.reject(new Error('Connection failed')));
    expect(view.root.findAllByProps({ role: 'status' })).toHaveLength(0);
    expect(view.root.findByProps({ role: 'alert' }).children).toContain('Connection failed');
    expect(view.root.findAllByType('button')[0].props.disabled).toBe(false);
    expect(state.push).not.toHaveBeenCalled();
  });

  it('shows loading through session lookup, token acquisition and the LiveKit connection', async () => {
    const request = deferred<typeof details>();
    state.loading = true;
    state.joinConference.mockReturnValue(request.promise);
    act(() => {
      view = create(page());
    });
    expect(view.root.findAllByProps({ role: 'status' })).toHaveLength(1);
    expect(state.joinConference).not.toHaveBeenCalled();
    state.loading = false;
    act(() => view.update(page()));
    expect(state.joinConference).toHaveBeenCalledWith(details.roomName);
    expect(view.root.findAllByProps({ role: 'status' })).toHaveLength(1);
    await act(async () => request.resolve(details));
    expect(view.root.findAllByProps({ role: 'status' })).toHaveLength(1);
    expect(view.root.findAllByProps({ 'data-conference': true })).toHaveLength(0);
    state.connectionState = 'connected';
    act(() => view.update(page()));
    expect(view.root.findAllByProps({ role: 'status' })).toHaveLength(0);
    expect(view.root.findAllByProps({ 'data-conference': true })).toHaveLength(1);
  });

  it('shows a spinner for guest creation and preserves the entered name after an error', async () => {
    const request = deferred<typeof details>();
    state.user = null;
    state.prepareConference.mockReturnValue(request.promise);
    act(() => {
      view = create(<CreateConferenceButton />);
    });
    act(() => view.root.findAllByType('button')[0].props.onClick());
    act(() =>
      view.root.findByProps({ name: 'displayName' }).props.onChange({ target: { value: 'Guest' } }),
    );
    act(() => {
      void view.root.findByType('form').props.onSubmit({ preventDefault() {} });
    });
    expect(view.root.findAllByProps({ role: 'status' })).toHaveLength(1);
    expect(view.root.findAllByType('form')).toHaveLength(0);
    await act(async () => request.reject(new Error('Connection failed')));
    expect(view.root.findByProps({ name: 'displayName' }).props.value).toBe('Guest');
    expect(view.root.findAllByProps({ role: 'status' })).toHaveLength(0);
  });

  it('keeps guest joining covered until LiveKit connects', async () => {
    const request = deferred<typeof details>();
    state.user = null;
    state.joinConferenceAsNewGuest.mockReturnValue(request.promise);
    act(() => {
      view = create(page());
    });
    act(() =>
      view.root.findByProps({ name: 'displayName' }).props.onChange({ target: { value: 'Guest' } }),
    );
    act(() => {
      void view.root.findByType('form').props.onSubmit({ preventDefault() {} });
    });
    expect(state.joinConferenceAsNewGuest).toHaveBeenCalledWith(details.roomName, 'Guest');
    expect(view.root.findAllByProps({ role: 'status' })).toHaveLength(1);
    expect(view.root.findAllByType('form')).toHaveLength(0);
    await act(async () => request.resolve(details));
    expect(view.root.findAllByProps({ role: 'status' })).toHaveLength(1);
    state.connectionState = 'connected';
    act(() => view.update(page()));
    expect(view.root.findAllByProps({ role: 'status' })).toHaveLength(0);
    expect(view.root.findAllByProps({ 'data-conference': true })).toHaveLength(1);
    expect(state.prepareConference).not.toHaveBeenCalled();
  });
});
