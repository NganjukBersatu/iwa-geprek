const OWN_FILE_ROUTE = '/api/static/';
/** Isian yang menunjuk berkas terjaga; `image_url` tidak ikut karena berisi gambar publik dan boleh menunjuk situs lain. */
const GUARDED_FILE_FIELD = /^(?:url|(?:[a-z_]+_)?(?:photo|receipt|proof|attachment)_url)$/;
const SERVER_FILE = /^https?:\/\/[^/?#]+\/static\//i;

/** Pembaca JSON.parse: berkas terjaga dibuka lewat domain halaman ini, karena cookie masuk tidak terkirim ke domain backend. */
export function withOwnFileAddress(key: string, value: unknown): unknown {
	if (typeof value !== 'string' || !GUARDED_FILE_FIELD.test(key)) return value;
	return value.replace(SERVER_FILE, OWN_FILE_ROUTE);
}
