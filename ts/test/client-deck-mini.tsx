/* eslint-disable sonarjs/no-clear-text-protocols -- fake socket URL, never dialed */
// A real BMP decode + the grid's computed CSS transform, with asymmetric known corner colours.
import { render } from 'preact';
import { act } from 'preact/test-utils';
import { DeckScreen } from '../src/web/client/deck/deck-screen.js';
import { FakeDeckSocket } from './helpers/fake-deck-socket.js';

/** 80x80 uncompressed bottom-up BGR BMP, as the existing Elgato Mini model sends it.
 *  Upright corners are red/green/blue/yellow. Elgato's Mini P=flipH after CW90
 *  (verify-orientation.ts) sends red/blue/green/yellow; these reflections invert themselves. */
function miniFrame(): Uint8Array<ArrayBuffer> {
  const side = 80,
    row = side * 3,
    size = 54 + row * side;
  const frame = new Uint8Array(4 + size);
  frame.set([1, 5, 1, 0]); // key 5, BMP
  const bmp = new DataView(frame.buffer, 4);
  bmp.setUint16(0, 0x4d42, true);
  bmp.setUint32(2, size, true);
  bmp.setUint32(10, 54, true);
  bmp.setUint32(14, 40, true);
  bmp.setInt32(18, side, true);
  bmp.setInt32(22, side, true);
  bmp.setUint16(26, 1, true);
  bmp.setUint16(28, 24, true);
  bmp.setUint32(34, row * side, true);
  const wireColours = [
    [255, 0, 0],
    [0, 0, 255],
    [0, 255, 0],
    [255, 255, 0],
  ];
  for (let y = 0; y < side; y++) {
    for (let x = 0; x < side; x++) {
      const colour = wireColours[(y >= 40 ? 2 : 0) + (x >= 40 ? 1 : 0)]!;
      const at = 4 + 54 + (side - 1 - y) * row + x * 3;
      frame.set([colour[2]!, colour[1]!, colour[0]!], at);
    }
  }
  return frame;
}

export async function runMiniDeck(
  root: HTMLElement,
  check: (ok: boolean, text: string) => void,
): Promise<void> {
  const sockets: FakeDeckSocket[] = [];
  await act(() =>
    render(
      <DeckScreen
        token="dbp_test"
        onUnauthorized={() => undefined}
        url="ws://test/deck/ws"
        createSocket={() => {
          const socket = new FakeDeckSocket();
          sockets.push(socket);
          return socket;
        }}
      />,
      root,
    ),
  );
  const socket = sockets[0]!;
  try {
    await act(() => {
      socket.open();
      socket.text({
        t: 'welcome',
        v: 1,
        brightness: 100,
        paired: true,
        deviceName: 'Mini',
        layout: {
          profile: 'mini',
          columns: 3,
          rows: 2,
          keyCount: 6,
          rotate: 0,
          imageTransform: { rotate: 90, flipH: true },
        },
      });
      socket.binary(miniFrame().buffer);
    });
    check(root.querySelectorAll('.deck-key').length === 6, 'Mini renders six keys');
    const image = root.querySelector<HTMLImageElement>('[data-key="5"] img')!;
    await image.decode();
    check(
      image.naturalWidth === 80 && image.naturalHeight === 80,
      'Mini decodes its native 80x80 BMP',
    );
    const matrix = new DOMMatrix(getComputedStyle(image).transform);
    const canvas = document.createElement('canvas');
    canvas.width = canvas.height = 80;
    const ctx = canvas.getContext('2d')!;
    ctx.translate(40, 40);
    ctx.transform(matrix.a, matrix.b, matrix.c, matrix.d, matrix.e, matrix.f);
    ctx.drawImage(image, -40, -40, 80, 80);
    const corners = [
      [1, 1],
      [78, 1],
      [1, 78],
      [78, 78],
    ].map(([x, y]) => [...ctx.getImageData(x!, y!, 1, 1).data].slice(0, 3));
    check(
      JSON.stringify(corners) ===
        JSON.stringify([
          [255, 0, 0],
          [0, 255, 0],
          [0, 0, 255],
          [255, 255, 0],
        ]),
      'Mini BMP corner colours are upright after the actual grid transform',
    );
    const key = root.querySelector<HTMLElement>('[data-key="5"]')!;
    await act(
      () =>
        void key.dispatchEvent(
          new PointerEvent('pointerdown', {
            pointerId: 1,
            bubbles: true,
            cancelable: true,
          }),
        ),
    );
    await act(() => {
      socket.text({ t: 'bye', reason: 'upgrade', reconnect: true });
      socket.drop();
    });
    check(
      root.textContent.includes('layout changed'),
      'Model change explains reconnect instead of reload',
    );
    for (let i = 0; i < 30 && sockets.length === 1; i++)
      await new Promise((resolve) => setTimeout(resolve, 100));
    check(sockets.length === 2, 'Model change reconnects without re-pairing the browser');
    const next = sockets[1]!;
    await act(() => {
      next.open();
      next.text({
        t: 'welcome',
        v: 1,
        brightness: 100,
        paired: false,
        deviceName: 'MK.2',
        layout: { profile: 'mk2', columns: 5, rows: 3, keyCount: 15, rotate: 180 },
      });
    });
    check(
      root.querySelectorAll('.deck-key').length === 15,
      'Reconnect accepts the authoritative new model grid',
    );
    check(
      root.querySelectorAll('.deck-key.down, .deck-key img').length === 0,
      'Old model holds and images are cleared',
    );
    check(next.keys().length === 0, 'Old model touches are never replayed');
  } finally {
    await act(() => render(null, root));
  }
}
