import { version } from '../../../../version.json';
import { RELEASE_FIXES, RELEASE_NOTES, RELEASE_REMOVALS } from './release-notes';

export type ReleaseNote = { icon: string; text: string };

/** notes: yang diperbarui; fixes: yang diperbaiki; removals: yang dihapus. */
export type Release = { version: string; notes: readonly ReleaseNote[]; fixes: readonly ReleaseNote[]; removals: readonly ReleaseNote[] };

// Versi baru membuat ringkasan ini tampil sekali lagi untuk setiap akun; versi dan ringkasannya milik klien.
export const WEB_RELEASE: Release = { version, notes: RELEASE_NOTES, fixes: RELEASE_FIXES, removals: RELEASE_REMOVALS };
