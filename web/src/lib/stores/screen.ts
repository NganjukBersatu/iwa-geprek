/** Whether the screen is narrower than a tablet right now; only for a starting state, layout itself follows the CSS breakpoints. */
export const onPhone = (): boolean => !window.matchMedia('(min-width: 40rem)').matches;
