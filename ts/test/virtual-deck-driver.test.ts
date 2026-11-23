import assert from 'tjs:assert';
import { VirtualDeckDriver } from '../src/main/virtual-deck/virtual-deck-driver.js';
import { hashJpeg } from '../src/shared/image-hash.js';
import type { BrowserDeckProfile } from '../src/devices/virtual/browser-deck-profiles.js';
import { MINI_MODEL } from '../src/devices/elgato/mini.js';
import { frameOrientation } from '../src/web/server/verify-orientation.js';
import { generateDeviceIdentity, getOrCreateDeviceIdentity } from '../src/infra/device-identity.js';
import {
  VIRTUAL_DECK_DEVICE_KEY,
  virtualDeckDeviceKey,
} from '../src/main/virtual-deck/virtual-deck-identity.js';
import { test, testAsync, summary } from './helpers/harness.js';

function rig(profile: BrowserDeckProfile = 'mk2'): {
  driver: VirtualDeckDriver;
  calls: string[];
  events: string[];
} {
  const driver = new VirtualDeckDriver(profile);
  const calls: string[] = [];
  const events: string[] = [];
  driver.setSink({
    frame: (k, d, f) => calls.push(`frame ${k} ${d.length} ${f}`),
    clear: (k) => calls.push(`clear ${k}`),
    brightness: (l) => calls.push(`brightness ${l}`),
  });
  driver.on('key', (e: { keyIndex: number; state: string }) =>
    events.push(`${e.keyIndex}:${e.state}`),
  );
  driver.on('disconnect', () => events.push('disconnect'));
  return { driver, calls, events };
}

console.log('\nvirtual deck driver');

const tick = (): Promise<void> => new Promise((resolve) => setTimeout(resolve, 5));

await testAsync('CORA images emit the raw frame hash off the ACK path, sink or not', async () => {
  const driver = new VirtualDeckDriver('mk2');
  const hashes: unknown[][] = [];
  driver.on('frameHash', (...args: unknown[]) => hashes.push(args));
  const bytes = new Uint8Array([1, 2, 3, 4, 5]);
  driver.renderCoraImage(3, bytes, 'jpeg');
  assert.deepEqual(hashes, [], 'nothing is hashed inside renderCoraImage');
  await tick();
  assert.deepEqual(hashes, [[3, hashJpeg(bytes)]]);
});

await testAsync('a burst hashes only the latest frame per key, one key per tick', async () => {
  const driver = new VirtualDeckDriver('mk2');
  const hashes: [number, string][] = [];
  driver.on('frameHash', (k: number, h: string) => hashes.push([k, h]));
  const first = new Uint8Array([1, 1, 1, 1]);
  const second = new Uint8Array([2, 2, 2, 2]);
  driver.renderCoraImage(0, first, 'jpeg');
  driver.renderCoraImage(0, second, 'jpeg');
  driver.renderCoraImage(1, first, 'jpeg');
  await tick();
  await tick();
  assert.deepEqual(hashes, [
    [0, hashJpeg(second)],
    [1, hashJpeg(first)],
  ]);
});

await testAsync('clearKey and close drop pending hashes', async () => {
  const driver = new VirtualDeckDriver('mk2');
  const hashes: unknown[] = [];
  driver.on('frameHash', (...args: unknown[]) => hashes.push(args));
  driver.renderCoraImage(0, new Uint8Array(8), 'jpeg');
  driver.clearKey(0);
  driver.renderCoraImage(1, new Uint8Array(8), 'jpeg');
  await driver.close();
  await tick();
  assert.deepEqual(hashes, []);
});

test('layout is the MK.2 grid with the 180° display rotation', () => {
  const { driver } = rig();
  assert.deepEqual(driver.layout(), {
    profile: 'mk2',
    columns: 5,
    rows: 3,
    keyCount: 15,
    rotate: 180,
  });
  assert.equal(driver.model.id, 'browser-deck-mk2');
});

test('Mini uses the existing CORA model and its mirrored quarter-turn BMP orientation', () => {
  const { driver, calls, events } = rig('mini');
  assert.deepEqual(driver.layout(), {
    profile: 'mini',
    columns: 3,
    rows: 2,
    keyCount: 6,
    rotate: 0,
    imageTransform: { rotate: 90, flipH: true },
  });
  // This is Elgato's hardware-verified pre-orientation, not an assumed MK.2 rotation.
  // A reflected quarter-turn is its own inverse.
  assert.deepEqual(driver.layout().imageTransform, frameOrientation('mini'));
  assert.equal(driver.model.cora.productId, MINI_MODEL.cora.productId);
  assert.equal(driver.model.cora.advertiseAs, 'mini');
  assert.deepEqual(
    [driver.model.keyWidth, driver.model.keyHeight, driver.model.image.format],
    [80, 80, 'bmp'],
  );
  assert.equal(driver.model.usbProductIds.length, 0);
  const bmp = new Uint8Array([0x42, 0x4d, 1, 2, 3]);
  driver.renderCoraImage(5, bmp, 'bmp');
  assert.equal(driver.snapshot().get(5)!.data, bmp, 'BMP bytes are forwarded without transcoding');
  driver.input(5, 'down');
  driver.input(5, 'up');
  assert.deepEqual(calls, ['frame 5 5 bmp']);
  assert.deepEqual(events, ['5:down', '5:up']);
});

test('model identities preserve existing MK.2 settings and keep distinct Mini serials', () => {
  const legacy = generateDeviceIdentity(VIRTUAL_DECK_DEVICE_KEY, 'My original browser deck');
  legacy.dockSerial = 'custom-dock-serial';
  const mk2 = getOrCreateDeviceIdentity(virtualDeckDeviceKey('mk2'), 'Unused default', [legacy]);
  const mini = getOrCreateDeviceIdentity(virtualDeckDeviceKey('mini'), 'Mini', mk2.devices);
  assert.equal(mk2.identity, legacy);
  assert.equal(mk2.created, false);
  assert.ok(mini.created);
  assert.ok(mini.identity.macAddress !== legacy.macAddress);
  assert.ok(mini.identity.childSerial.slice(0, 12) !== legacy.childSerial.slice(0, 12));
  const returned = getOrCreateDeviceIdentity(virtualDeckDeviceKey('mk2'), 'Unused', mini.devices);
  assert.equal(returned.identity.dockSerial, 'custom-dock-serial');
  assert.equal(returned.identity.mdnsServiceName, 'My original browser deck');
  assert.equal(returned.devices.length, 2);
});

test('renderCoraImage stores the frame and forwards it; snapshot has the latest per key', () => {
  const { driver, calls } = rig();
  driver.renderCoraImage(3, new Uint8Array([1, 2]), 'jpeg');
  driver.renderCoraImage(3, new Uint8Array([9]), 'jpeg');
  assert.deepEqual(calls, ['frame 3 2 jpeg', 'frame 3 1 jpeg']);
  assert.equal(driver.snapshot().size, 1);
  assert.deepEqual([...driver.snapshot().get(3)!.data], [9]);
});

test('clearKey and setBrightness are forwarded and remembered', () => {
  const { driver, calls } = rig();
  driver.renderCoraImage(1, new Uint8Array([1]), 'jpeg');
  driver.clearKey(1);
  driver.setBrightness(40);
  assert.deepEqual(calls.slice(1), ['clear 1', 'brightness 40']);
  assert.equal(driver.snapshot().size, 0);
  assert.equal(driver.brightnessLevel(), 40);
});

await testAsync('input emits key with an MK.2 index and never disconnects', async () => {
  const { driver, events } = rig();
  driver.input(14, 'down');
  driver.input(14, 'up');
  await driver.close();
  assert.deepEqual(events, ['14:down', '14:up']);
});

await testAsync('no-op methods do not throw and nothing reaches a detached sink', async () => {
  const { driver, calls } = rig();
  driver.sendSplashImage(0, new Uint8Array(0), driver.model.image);
  driver.renderTouchImage();
  driver.setTouchStripMask();
  driver.restoreTouchSegments();
  driver.setTouchStripOptions();
  driver.applyOverrides(undefined, driver.model);
  driver.setLogLevel();
  await driver.close();
  driver.renderCoraImage(0, new Uint8Array(1), 'jpeg');
  assert.deepEqual(calls, []);
});

summary();
