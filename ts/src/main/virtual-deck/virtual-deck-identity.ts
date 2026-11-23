import type { BrowserDeckProfile } from '../../devices/virtual/browser-deck-profiles.js';
import { SERIAL_KEY_PREFIX } from '../../infra/device-identity.js';

/** Keep the original MK.2 key so existing Elgato pairing and profiles survive this update. */
export const VIRTUAL_DECK_DEVICE_KEY = `${SERIAL_KEY_PREFIX}virtual-deck-1`;

/** Elgato identifies a model by its serial: changing the grid must not reuse another model's. */
export function virtualDeckDeviceKey(profile: BrowserDeckProfile): string {
  return profile === 'mk2' ? VIRTUAL_DECK_DEVICE_KEY : `${VIRTUAL_DECK_DEVICE_KEY}:${profile}`;
}
