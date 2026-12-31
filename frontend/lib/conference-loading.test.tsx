import { createElement, type ReactNode } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { act, create, type ReactTestRenderer } from 'react-test-renderer';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { CreateConferenceButton } from './CreateConferenceButton';
import { ClientApiError } from './auth-client';
import { LoginDialog } from './LoginDialog';
import { GuestDialog } from './GuestDialog';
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
  createGuestAndJoinConference: vi.fn(),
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
  createGuestAndJoinConference: state.createGuestAndJoinConference,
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
    act(() => view.root.findByType('form').props.onSubmit({ preventDefault() {} }));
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
    act(() => view.root.findByType('form').props.onSubmit({ preventDefault() {} }));
    await act(async () => request.reject(new Error('Connection failed')));
    expect(view.root.findAllByProps({ role: 'status' })).toHaveLength(0);
    expect(view.root.findByProps({ role: 'alert' }).children).toContain('Connection failed');
    expect(view.root.findByProps({ type: 'submit' }).props.disabled).toBe(false);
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

  it('generates a name once, changes it on demand and keeps it after a failed request', async () => {
    state.prepareConference.mockRejectedValue(new Error('Connection failed'));
    act(() => {
      view = create(<CreateConferenceButton />);
    });
    const first = view.root.findByProps({ name: 'name' }).props.value;
    expect(first.trim()).not.toBe('');
    expect(view.root.findByProps({ name: 'description' }).props.value).toBe('');
    act(() =>
      view.root.findByProps({ 'aria-label': 'Предложить другое название' }).props.onClick(),
    );
    const next = view.root.findByProps({ name: 'name' }).props.value;
    expect(next).not.toBe(first);
    act(() =>
      view.root
        .findByProps({ name: 'description' })
        .props.onChange({ target: { value: 'Описание встречи' } }),
    );
    await act(async () => view.root.findByType('form').props.onSubmit({ preventDefault() {} }));
    expect(state.prepareConference).toHaveBeenCalledWith(null, expect.any(Function), {
      name: next,
      description: 'Описание встречи',
    });
    expect(view.root.findByProps({ name: 'name' }).props.value).toBe(next);
    expect(view.root.findByProps({ name: 'description' }).props.value).toBe('Описание встречи');
    act(() => view.root.findByProps({ name: 'name' }).props.onChange({ target: { value: '   ' } }));
    expect(view.root.findByProps({ type: 'submit' }).props.disabled).toBe(true);
    state.prepareConference.mockClear();
    act(() => view.root.findByType('form').props.onSubmit({ preventDefault() {} }));
    expect(state.prepareConference).not.toHaveBeenCalled();
  });

  it('opens login for an anonymous creator without calling deleted guest APIs', () => {
    state.user = null;
    act(() => {
      view = create(<CreateConferenceButton />);
    });
    act(() => view.root.findByType('form').props.onSubmit({ preventDefault() {} }));
    expect(view.root.findByType(LoginDialog).props.open).toBe(true);
    expect(state.prepareConference).not.toHaveBeenCalled();
    expect(view.root.findAllByProps({ name: 'displayName' })).toHaveLength(0);
  });

  it('allows an existing guest session to join using the common token request', async () => {
    const request = deferred<typeof details>();
    state.user = null;
    state.joinConference.mockReturnValue(request.promise);
    act(() => {
      view = create(page());
    });
    expect(state.joinConference).toHaveBeenCalledWith(details.roomName);
    expect(view.root.findAllByProps({ role: 'status' })).toHaveLength(1);
    await act(async () => request.resolve(details));
    expect(view.root.findAllByProps({ role: 'status' })).toHaveLength(1);
    state.connectionState = 'connected';
    act(() => view.update(page()));
    expect(view.root.findAllByProps({ 'data-conference': true })).toHaveLength(1);
    expect(state.prepareConference).not.toHaveBeenCalled();
  });

  it('offers guest name entry after a 401 with an option to sign in', async () => {
    state.user = null;
    state.joinConference.mockRejectedValue(new ClientApiError(401, 'Войдите снова.'));
    await act(async () => {
      view = create(page());
    });
    expect(view.root.findByType(LoginDialog).props.open).toBe(false);
    expect(view.root.findByType(GuestDialog).props.open).toBe(true);
    expect(view.root.findAllByProps({ name: 'displayName' })).toHaveLength(1);
    expect(view.root.findAllByProps({ role: 'status' })).toHaveLength(0);
    act(() => view.root.findByType(GuestDialog).props.onSignIn());
    expect(view.root.findByType(GuestDialog).props.open).toBe(false);
    expect(view.root.findByType(LoginDialog).props.open).toBe(true);
    act(() => view.root.findByType(LoginDialog).props.onClose());
    expect(view.root.findByType(GuestDialog).props.open).toBe(true);
  });

  it('creates a guest from the entered name and keeps loading until LiveKit connects', async () => {
    state.user = null;
    state.joinConference.mockRejectedValue(new ClientApiError(401, 'Войдите снова.'));
    const request = deferred<typeof details>();
    state.createGuestAndJoinConference.mockReturnValue(request.promise);
    await act(async () => {
      view = create(page());
    });
    let submitting: Promise<void>;
    act(() => {
      submitting = view.root.findByType(GuestDialog).props.onContinue('Guest');
    });
    expect(state.createGuestAndJoinConference).toHaveBeenCalledWith('Guest', details.roomName);
    expect(view.root.findAllByProps({ role: 'status' })).toHaveLength(1);
    act(() => {
      void view.root.findByType(GuestDialog).props.onContinue('Duplicate');
    });
    expect(state.createGuestAndJoinConference).toHaveBeenCalledTimes(1);
    await act(async () => {
      request.resolve(details);
      await submitting;
    });
    expect(view.root.findByType(GuestDialog).props.open).toBe(false);
    expect(view.root.findAllByProps({ role: 'status' })).toHaveLength(1);
    state.connectionState = 'connected';
    act(() => view.update(page()));
    expect(view.root.findAllByProps({ 'data-conference': true })).toHaveLength(1);
  });

  it('keeps guest entry open and reports creation failures', async () => {
    state.user = null;
    state.joinConference.mockRejectedValue(new ClientApiError(401, 'Войдите снова.'));
    state.createGuestAndJoinConference.mockRejectedValue(
      new ClientApiError(404, 'Конференция не найдена.'),
    );
    await act(async () => {
      view = create(page());
    });
    await act(async () => view.root.findByType(GuestDialog).props.onContinue('Guest'));
    expect(view.root.findByType(GuestDialog).props.open).toBe(true);
    expect(view.root.findByType(GuestDialog).props.pending).toBe(false);
    expect(view.root.findByType(GuestDialog).props.error).toBe('Конференция не найдена.');
  });
});
