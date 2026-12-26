import { restoreSession } from '$lib/auth/restore-session';
import { isSignedIn } from '$lib/auth/session';

// Dijalankan sebelum kerangka dibuat, supaya pilihan cabang dan jumlah baris terbaca untuk akun yang benar.
export async function load(): Promise<void> {
	if (!isSignedIn()) await restoreSession();
}
