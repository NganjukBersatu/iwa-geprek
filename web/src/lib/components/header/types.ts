/** The one way back from a page: an address, or an action for a page that must ask first. */
export type Back = { label: string; href?: string; onclick?: () => void; disabled?: boolean };
