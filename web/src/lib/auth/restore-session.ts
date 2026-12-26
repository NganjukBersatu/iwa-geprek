import { api } from '$lib/api';
import { mayEnterWeb, saveSession } from './session';

/** Cookie di server yang menentukan siapa yang masuk; salinan akun di halaman bisa hilang sementara sesinya masih berlaku. */
export async function restoreSession(): Promise<boolean> {
	try {
		const user = await api.auth.me();
		if (!mayEnterWeb(user)) return false;
		saveSession(user);
		return true;
	} catch {
		// Ditolak atau tidak terjangkau sama-sama berujung di halaman masuk, tanpa mencabut apa pun.
		return false;
	}
}
